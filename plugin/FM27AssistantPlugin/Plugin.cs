using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using BepInEx;
using BepInEx.Logging;
using BepInEx.Unity.IL2CPP;
using FM.GamePlugin;
using FM.UI;
using HarmonyLib;
using Il2CppInterop.Runtime;
using SI.Bindable;
using SI.Bindable.Reference.Core;
using SI.Core;
using SI.Interop;
using UnityEngine;

namespace FM27AssistantPlugin
{
    [BepInPlugin("com.fm27assistant.livebridge", "FM27 Assistant Live Bridge", "1.3.3")]
    public class Plugin : BasePlugin
    {
        internal static ManualLogSource Logger;
        internal static BridgeServer Server;
        internal static Harmony HarmonyInstance;

        public override void Load()
        {
            Logger = Log;
            Logger.LogInfo("FM27 Assistant Live Bridge v1.3.3 carregando...");
            Server = new BridgeServer();
            AddComponent<BridgeBehaviour>();
            Logger.LogInfo("FM27 Assistant Live Bridge v1.3.3 inicializado na porta 3828!");
        }
    }

    internal static class EventSpyPatch
    {
        public static void OnSendEvent(uint eventID, InteropReference objectTo, TypedValue data)
        {
            try
            {
                Plugin.Server?.RecordSentEvent(eventID, objectTo, data);
            }
            catch { }
        }
    }

    public class BridgeBehaviour : MonoBehaviour
    {
        public BridgeBehaviour(IntPtr ptr) : base(ptr) { }

        public void Awake()
        {
            DontDestroyOnLoad(gameObject);
            Plugin.Server?.Start();
        }

        public void Update()
        {
            Plugin.Server?.PumpMainThread();
        }

        public void OnDestroy()
        {
            Plugin.Server?.Stop();
        }
    }

    internal class BridgeServer
    {
        private const int HttpPort = 3828;
        private HttpListener _listener;
        private Thread _serverThread;
        private volatile bool _running;

        private readonly ConcurrentQueue<Action> _mainThreadQueue = new ConcurrentQueue<Action>();
        private readonly SemaphoreSlim _queryGate = new SemaphoreSlim(1, 1);
        private readonly Dictionary<string, CachedRef> _refCache = new Dictionary<string, CachedRef>();
        private readonly Dictionary<string, string> _identityToHandle = new Dictionary<string, string>();
        private readonly Dictionary<string, TypedValue> _tvCache = new Dictionary<string, TypedValue>();
        private readonly ConcurrentQueue<object> _recentEvents = new ConcurrentQueue<object>();
        private volatile bool _spyEnabled = false;
        private bool _spyPatched = false;

        private int _nextRefId = 1;
        private int _nextTvId = 1;
        private int _nextQueryId = 1;
        private Il2CppSystem.Object _callbackOwner;

        private class CachedRef
        {
            public string Handle;
            public string TypeName;
            public string ReferenceName;
            public string Identity;
            public Il2CppSystem.Object Obj;
        }

        public void Start()
        {
            if (_running) return;
            _callbackOwner = new Il2CppSystem.Object();
            try
            {
                _listener = new HttpListener();
                _listener.Prefixes.Add($"http://127.0.0.1:{HttpPort}/");
                _listener.Start();
                _running = true;

                _serverThread = new Thread(ServerLoop)
                {
                    IsBackground = true,
                    Name = "FM27AssistantHttp"
                };
                _serverThread.Start();
                Plugin.Logger?.LogInfo($"HTTP Bridge v1.2.0 escutando em http://127.0.0.1:{HttpPort}/");
            }
            catch (Exception ex)
            {
                Plugin.Logger?.LogError($"Falha ao iniciar HttpListener na porta {HttpPort}: {ex}");
            }
        }

        public void Stop()
        {
            _running = false;
            try { _listener?.Stop(); } catch { }
            try { _listener?.Close(); } catch { }
        }

        public void PumpMainThread()
        {
            int processed = 0;
            while (processed < 32 && _mainThreadQueue.TryDequeue(out var action))
            {
                try { action(); }
                catch (Exception ex) { Plugin.Logger?.LogError($"[MainThreadQueue] Erro: {ex}"); }
                processed++;
            }
        }

        public void RecordSentEvent(uint eventId, InteropReference target, TypedValue data)
        {
            if (!_spyEnabled) return;
            string eventName = Enum.IsDefined(typeof(InteropEventIDs), eventId)
                ? ((InteropEventIDs)eventId).ToString()
                : eventId.ToString();

            if (eventName.Contains("DebugServer") || eventName.Contains("Audit")) return;

            string targetHandle = target != null ? RegisterRef(target) : null;
            string targetRefType = (targetHandle != null && _refCache.TryGetValue(targetHandle, out var c)) ? c.ReferenceName : null;
            string tvHandle = (data != null && !data.IsNull) ? RegisterTypedValue(data) : null;
            string dataStr = null;
            string dataType = null;
            object recordDump = null;
            try
            {
                if (data != null && !data.IsNull)
                {
                    dataType = data.DataType?.FullName;
                    dataStr = data.AsString();
                    var raw = data.Get();
                    var rec = raw?.TryCast<Record>();
                    if (rec != null)
                    {
                        recordDump = DumpRecordEntries(rec);
                    }
                }
            }
            catch { }

            _recentEvents.Enqueue(new
            {
                ts = System.DateTime.UtcNow.ToString("HH:mm:ss.fff"),
                eventId,
                eventName,
                targetHandle,
                targetRefType,
                tvHandle,
                dataType,
                dataStr,
                recordEntries = recordDump
            });

            while (_recentEvents.Count > 50)
                _recentEvents.TryDequeue(out _);
        }

        private object ToggleSpy(bool enable)
        {
            _spyEnabled = enable;
            if (enable && !_spyPatched)
            {
                try
                {
                    Plugin.HarmonyInstance = new Harmony("com.fm27assistant.livebridge");
                    var sendEventMethod = AccessTools.Method(typeof(GameInteropSubsystem), nameof(GameInteropSubsystem.SendEvent));
                    if (sendEventMethod != null)
                    {
                        var postfix = new HarmonyMethod(typeof(EventSpyPatch), nameof(EventSpyPatch.OnSendEvent));
                        Plugin.HarmonyInstance.Patch(sendEventMethod, postfix: postfix);
                        _spyPatched = true;
                    }
                }
                catch (Exception ex)
                {
                    return new { ok = false, error = ex.Message };
                }
            }
            return new { ok = true, spyEnabled = _spyEnabled, spyPatched = _spyPatched };
        }

        private void ServerLoop()
        {
            while (_running)
            {
                try
                {
                    var ctx = _listener.GetContext();
                    ThreadPool.QueueUserWorkItem(HandleRequestWorker, ctx);
                }
                catch (HttpListenerException)
                {
                    if (!_running) break;
                }
                catch (Exception ex)
                {
                    Plugin.Logger?.LogError($"[ServerLoop] Erro: {ex.Message}");
                }
            }
        }

        private void HandleRequestWorker(object state)
        {
            HandleRequest((HttpListenerContext)state);
        }

        private T RunOnMainThread<T>(Func<T> func, int timeoutMs = 5000)
        {
            var tcs = new TaskCompletionSource<T>(TaskCreationOptions.RunContinuationsAsynchronously);
            _mainThreadQueue.Enqueue(() =>
            {
                try { tcs.TrySetResult(func()); }
                catch (Exception ex) { tcs.TrySetException(ex); }
            });

            if (!tcs.Task.Wait(timeoutMs))
                throw new TimeoutException($"Timeout na Main Thread ({timeoutMs}ms)");
            return tcs.Task.GetAwaiter().GetResult();
        }

        private void HandleRequest(HttpListenerContext ctx)
        {
            try
            {
                ctx.Response.Headers.Add("Access-Control-Allow-Origin", "*");
                ctx.Response.Headers.Add("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
                ctx.Response.Headers.Add("Access-Control-Allow-Headers", "Content-Type");

                if (ctx.Request.HttpMethod == "OPTIONS")
                {
                    ctx.Response.StatusCode = 200;
                    ctx.Response.Close();
                    return;
                }

                string path = ctx.Request.Url.AbsolutePath.TrimEnd('/');
                var query = ParseQuery(ctx.Request.Url.Query);
                object responseObj;

                if (path == "" || path == "/health")
                {
                    responseObj = RunOnMainThread(GetHealth);
                }
                else if (path == "/tree")
                {
                    string prefix = query.TryGetValue("prefix", out var p) ? p : "";
                    int maxDepth = query.TryGetValue("depth", out var d) && int.TryParse(d, out var di) ? di : 2;
                    int maxNodes = query.TryGetValue("limit", out var l) && int.TryParse(l, out var li) ? li : 250;
                    responseObj = RunOnMainThread(() => DumpTree(prefix, maxDepth, maxNodes));
                }
                else if (path == "/tree/find")
                {
                    string refType = query.TryGetValue("refType", out var rt) ? rt : "";
                    string nameContains = query.TryGetValue("name", out var nm) ? nm : "";
                    int limit = query.TryGetValue("limit", out var lm) && int.TryParse(lm, out var li) ? li : 40;
                    responseObj = RunOnMainThread(() => FindInTree(refType, nameContains, limit));
                }
                else if (path == "/schema")
                {
                    string refName = query.TryGetValue("ref", out var r) ? r : "";
                    string filter = query.TryGetValue("filter", out var f) ? f : "";
                    responseObj = RunOnMainThread(() => InspectSchema(refName, filter));
                }
                else if (path == "/refs")
                {
                    string filter = query.TryGetValue("filter", out var f) ? f : "";
                    responseObj = RunOnMainThread(() => ListRegisteredReferences(filter));
                }
                else if (path == "/contexts")
                {
                    string filter = query.TryGetValue("filter", out var f) ? f : "";
                    responseObj = RunOnMainThread(() => ListRegisteredContexts(filter));
                }
                else if (path == "/record")
                {
                    string refHandle = query.TryGetValue("ref", out var rh) ? rh : "";
                    string tvHandle = query.TryGetValue("tv", out var tvh) ? tvh : "";
                    responseObj = RunOnMainThread(() => InspectRecord(refHandle, tvHandle));
                }
                else if (path == "/events/recent")
                {
                    responseObj = new { spyEnabled = _spyEnabled, count = _recentEvents.Count, events = _recentEvents.ToArray() };
                }
                else if (path == "/events/spy")
                {
                    bool on = query.TryGetValue("on", out var v) && (v == "1" || v.Equals("true", StringComparison.OrdinalIgnoreCase));
                    responseObj = RunOnMainThread(() => ToggleSpy(on));
                }
                else if (path == "/query")
                {
                    string refHandle = query.TryGetValue("ref", out var rh) ? rh : "";
                    string propPath = query.TryGetValue("path", out var pp) ? pp : "";
                    string ctxSpec = query.TryGetValue("ctx", out var cs) ? cs : "";
                    bool cacheTv = query.TryGetValue("cacheTv", out var ctv) && (ctv == "1" || ctv.Equals("true", StringComparison.OrdinalIgnoreCase));
                    int timeoutMs = query.TryGetValue("timeout", out var t) && int.TryParse(t, out var ti) ? ti : 2500;
                    responseObj = QueryBindingSync(refHandle, propPath, ParseCtxSpec(ctxSpec), cacheTv, timeoutMs);
                }
                else if (path == "/batch" && ctx.Request.HttpMethod == "POST")
                {
                    using var reader = new StreamReader(ctx.Request.InputStream, Encoding.UTF8);
                    string body = reader.ReadToEnd();
                    responseObj = HandleBatchQuery(body);
                }
                else if (path == "/event" && ctx.Request.HttpMethod == "POST")
                {
                    using var reader = new StreamReader(ctx.Request.InputStream, Encoding.UTF8);
                    string body = reader.ReadToEnd();
                    responseObj = RunOnMainThread(() => HandleSendEvent(body));
                }
                else if (path == "/cache/clear")
                {
                    responseObj = RunOnMainThread(() =>
                    {
                        _refCache.Clear();
                        _identityToHandle.Clear();
                        _tvCache.Clear();
                        _nextRefId = 1;
                        _nextTvId = 1;
                        return new { cleared = true };
                    });
                }
                else
                {
                    ctx.Response.StatusCode = 404;
                    responseObj = new { error = "Endpoint nao encontrado", path };
                }

                WriteJson(ctx.Response, responseObj);
            }
            catch (Exception ex)
            {
                try
                {
                    ctx.Response.StatusCode = 500;
                    WriteJson(ctx.Response, new { error = ex.Message, type = ex.GetType().Name });
                }
                catch { }
            }
        }

        private BindingSubsystem GetBindings() => GameSubsystems.GetOptional<BindingSubsystem>();
        private GameInteropSubsystem GetInterop() => GameSubsystems.GetOptional<GameInteropSubsystem>();

        private object GetHealth()
        {
            var bindings = GetBindings();
            var interop = GetInterop();
            GameReference gameRef = null;
            try { gameRef = GameReference.Instance; } catch { }

            string gameRefHandle = gameRef != null ? RegisterRef(gameRef) : null;

            return new
            {
                ok = true,
                plugin = "FM27AssistantPlugin",
                version = "1.3.3",
                unityVersion = Application.unityVersion,
                hasBindings = bindings != null,
                hasInterop = interop != null,
                hasGameReference = gameRef != null,
                gameRefHandle,
                cachedRefs = _refCache.Count,
                cachedTvs = _tvCache.Count
            };
        }

        private string RegisterTypedValue(TypedValue tv)
        {
            if (tv == null || tv.IsNull) return null;
            TypedValue copy = tv;
            try { copy = TypedValue.CreateCopyFrom(tv); } catch { }
            string handle = $"tv_{_nextTvId++}";
            if (_tvCache.Count > 500)
            {
                // Mantem o cache enxuto sem acumular centenas de TypedValues pooled
                var toRemove = new List<string>();
                int drop = _tvCache.Count - 250;
                foreach (var k in _tvCache.Keys)
                {
                    toRemove.Add(k);
                    if (toRemove.Count >= drop) break;
                }
                foreach (var k in toRemove) _tvCache.Remove(k);
            }
            _tvCache[handle] = copy;
            return handle;
        }

        private string RegisterRef(Il2CppSystem.Object obj)
        {
            if (obj == null || obj.Pointer == IntPtr.Zero) return null;
            if (_refCache.Count > 3000)
            {
                // Remove DynamicReferences antigos sem tocar em InteropReferences ativos (manager, team, players)
                var dynKeys = new List<string>();
                foreach (var kv in _refCache)
                {
                    if (string.IsNullOrEmpty(kv.Value.Identity))
                        dynKeys.Add(kv.Key);
                    if (dynKeys.Count >= 1500) break;
                }
                foreach (var k in dynKeys) _refCache.Remove(k);
            }

            string typeName = obj.GetIl2CppType()?.FullName ?? obj.GetType().FullName;
            string refName = typeName;
            string identity = null;

            var interopRef = obj.TryCast<InteropReference>();
            if (interopRef != null)
            {
                try { identity = interopRef.GetPersistentIdentity(); } catch { }
                try
                {
                    var idInfo = ReferenceIdentifierSet.Instance?.GetInfo(interopRef.ID);
                    if (idInfo != null && !string.IsNullOrEmpty(idInfo.Name))
                        refName = idInfo.Name;
                }
                catch { }
            }
            else
            {
                var dataRef = obj.TryCast<IDataReference>();
                if (dataRef != null)
                {
                    try
                    {
                        var idInfo = ReferenceIdentifierSet.Instance?.GetInfo(dataRef.ID);
                        if (idInfo != null && !string.IsNullOrEmpty(idInfo.Name))
                            refName = idInfo.Name;
                    }
                    catch { }
                }
            }

            string dedupKey = !string.IsNullOrEmpty(identity) ? $"{refName}:{identity}" : null;
            if (dedupKey != null && _identityToHandle.TryGetValue(dedupKey, out var existingHandle))
            {
                _refCache[existingHandle].Obj = obj;
                return existingHandle;
            }

            string handle = $"ref_{_nextRefId++}";
            _refCache[handle] = new CachedRef
            {
                Handle = handle,
                TypeName = typeName,
                ReferenceName = refName,
                Identity = identity,
                Obj = obj
            };
            if (dedupKey != null) _identityToHandle[dedupKey] = handle;
            return handle;
        }

        private object SerializeTypedValue(TypedValue tv, int depth = 0, bool cacheRawTv = false)
        {
            if (tv == null || tv.IsNull) return null;

            // 1. NumericTypedValue -> ler DynamicNumber nativo
            var numTv = tv.TryCast<NumericTypedValue>();
            if (numTv != null)
            {
                try
                {
                    var dn = numTv.Value;
                    if (dn.Kind == DynamicNumber.NumberKind.FloatingPoint)
                        return dn.GetDouble();
                    if (dn.Kind == DynamicNumber.NumberKind.UnsignedWhole)
                        return dn.GetULong(DynamicNumber.FloatToWholeConversion.Round);
                    if (dn.Kind == DynamicNumber.NumberKind.SignedWhole)
                        return dn.GetLong(DynamicNumber.FloatToWholeConversion.Round);
                    return null;
                }
                catch
                {
                    try { return tv.AsString(); } catch { return null; }
                }
            }

            // 2. GameDate -> converter para ISO
            var gdTv = tv.TryCast<TypedValue<GameDate>>();
            if (gdTv != null)
            {
                try
                {
                    var dt = GameDate.ToDateTime(gdTv.Value);
                    return new
                    {
                        __date = true,
                        iso = $"{dt.Year:D4}-{dt.Month:D2}-{dt.Day:D2}",
                        display = $"{dt.Day:D2}/{dt.Month:D2}/{dt.Year:D4}",
                        year = dt.Year,
                        month = dt.Month,
                        day = dt.Day
                    };
                }
                catch { }
            }

            // 3. Boolean TypedValue
            var boolTv = tv.TryCast<TypedValue<bool>>();
            if (boolTv != null) return boolTv.Value;

            string dataTypeName = null;
            try { dataTypeName = tv.DataType?.FullName; } catch { }

            Il2CppSystem.Object raw = null;
            try { raw = tv.Get(); } catch { }
            if (raw == null)
            {
                try { return tv.AsString(); } catch { return null; }
            }

            var result = SerializeIl2CppObject(raw, dataTypeName, depth);
            if (cacheRawTv && result is not string && result is not long && result is not double && result is not bool)
            {
                return new
                {
                    __tv = RegisterTypedValue(tv),
                    dataType = dataTypeName,
                    value = result
                };
            }
            return result;
        }

        private object SerializeIl2CppObject(Il2CppSystem.Object raw, string hintType = null, int depth = 0)
        {
            if (raw == null) return null;
            string typeName = raw.GetIl2CppType()?.FullName ?? hintType ?? raw.GetType().FullName;

            if (typeName == "System.String") return raw.ToString();
            if (typeName == "System.Boolean") return string.Equals(raw.ToString(), "True", StringComparison.OrdinalIgnoreCase);
            if (typeName == "System.Int32" || typeName == "System.Int64" || typeName == "System.Int16" || typeName == "System.Byte" || typeName == "System.SByte" || typeName == "System.UInt32")
            {
                if (long.TryParse(raw.ToString(), out var lv)) return lv;
            }
            if (typeName == "System.Single" || typeName == "System.Double" || typeName == "System.Decimal")
            {
                if (double.TryParse(raw.ToString(), System.Globalization.NumberStyles.Any, System.Globalization.CultureInfo.InvariantCulture, out var dv)) return dv;
            }

            var interopRef = raw.TryCast<InteropReference>();
            if (interopRef != null)
            {
                string handle = RegisterRef(interopRef);
                var cached = _refCache[handle];
                return new
                {
                    __ref = handle,
                    refType = cached.ReferenceName,
                    clrType = cached.TypeName,
                    identity = cached.Identity
                };
            }

            var dataRef = raw.TryCast<IDataReference>();
            if (dataRef != null)
            {
                string handle = RegisterRef(raw);
                var cached = _refCache[handle];
                return new
                {
                    __ref = handle,
                    refType = cached.ReferenceName,
                    clrType = cached.TypeName
                };
            }

            if (depth < 3)
            {
                var ilist = raw.TryCast<Il2CppSystem.Collections.IList>();
                var icol = raw.TryCast<Il2CppSystem.Collections.ICollection>();
                if (ilist != null && icol != null)
                {
                    var items = new List<object>();
                    int total = icol.Count;
                    int count = Math.Min(total, 200);
                    for (int i = 0; i < count; i++)
                    {
                        try
                        {
                            var elem = ilist[i];
                            if (elem == null) { items.Add(null); continue; }
                            var elemTv = elem.TryCast<TypedValue>();
                            items.Add(elemTv != null ? SerializeTypedValue(elemTv, depth + 1, false) : SerializeIl2CppObject(elem, null, depth + 1));
                        }
                        catch (Exception ex) { items.Add(new { error = ex.Message }); }
                    }
                    return new { __list = true, count = total, items };
                }
            }

            string strVal = null;
            try { strVal = raw.ToString(); } catch { }
            return new { __type = typeName, value = strVal };
        }

        private object DumpTree(string prefix, int maxDepth, int maxNodes)
        {
            var bindings = GetBindings();
            if (bindings == null) return new { error = "BindingSubsystem indisponivel" };

            var root = bindings.RootNode;
            if (root == null) return new { error = "RootNode nulo" };

            var results = new List<object>();
            WalkNode(root, "", prefix, 0, maxDepth, maxNodes, results);
            return new { prefix, count = results.Count, nodes = results };
        }

        private void WalkNode(IReadOnlyNode node, string currentPath, string prefix, int depth, int maxDepth, int maxNodes, List<object> results)
        {
            if (node == null || results.Count >= maxNodes) return;

            string nodeName = node.Name ?? "";
            string fullPath = string.IsNullOrEmpty(currentPath) ? nodeName : $"{currentPath}.{nodeName}";

            bool matchesPrefix = string.IsNullOrEmpty(prefix)
                || fullPath.StartsWith(prefix, StringComparison.OrdinalIgnoreCase)
                || prefix.StartsWith(fullPath, StringComparison.OrdinalIgnoreCase);

            if (!string.IsNullOrEmpty(fullPath) && (string.IsNullOrEmpty(prefix) || fullPath.StartsWith(prefix, StringComparison.OrdinalIgnoreCase)))
            {
                object val = null;
                try { val = SerializeTypedValue(node.Value, 0, false); } catch { }
                results.Add(new { path = fullPath, children = node.ChildCount, propId = node.PropID.ID, value = val });
            }

            if (depth >= maxDepth || !matchesPrefix) return;

            var child = node.FirstChild;
            while (child != null && results.Count < maxNodes)
            {
                WalkNode(child, fullPath, prefix, depth + 1, maxDepth, maxNodes, results);
                child = child.NextSibling;
            }
        }

        private object FindInTree(string refTypeFilter, string nameContains, int limit)
        {
            var bindings = GetBindings();
            if (bindings == null) return new { error = "BindingSubsystem indisponivel" };
            var root = bindings.RootNode;
            if (root == null) return new { error = "RootNode nulo" };

            var results = new List<object>();
            int visited = 0;
            FindRecursive(root, "", refTypeFilter, nameContains, limit, ref visited, results);
            return new { visited, count = results.Count, matches = results };
        }

        private void FindRecursive(IReadOnlyNode node, string currentPath, string refTypeFilter, string nameContains, int limit, ref int visited, List<object> results)
        {
            if (node == null || results.Count >= limit || visited > 25000) return;
            visited++;

            string nodeName = node.Name ?? "";
            string fullPath = string.IsNullOrEmpty(currentPath) ? nodeName : $"{currentPath}.{nodeName}";

            bool hit = false;
            object val = null;

            if (!string.IsNullOrEmpty(nameContains) && nodeName.IndexOf(nameContains, StringComparison.OrdinalIgnoreCase) >= 0)
            {
                hit = true;
                try { val = SerializeTypedValue(node.Value, 0, false); } catch { }
            }
            else if (!string.IsNullOrEmpty(refTypeFilter))
            {
                try
                {
                    var tv = node.Value;
                    if (tv != null && !tv.IsNull)
                    {
                        var raw = tv.Get();
                        if (raw != null)
                        {
                            var iref = raw.TryCast<InteropReference>();
                            if (iref != null)
                            {
                                var rName = ReferenceIdentifierSet.Instance?.GetInfo(iref.ID)?.Name ?? raw.GetIl2CppType()?.FullName ?? "";
                                if (rName.IndexOf(refTypeFilter, StringComparison.OrdinalIgnoreCase) >= 0)
                                {
                                    hit = true;
                                    val = SerializeIl2CppObject(raw, null, 0);
                                }
                            }
                            else
                            {
                                var dref = raw.TryCast<IDataReference>();
                                if (dref != null)
                                {
                                    var rName = ReferenceIdentifierSet.Instance?.GetInfo(dref.ID)?.Name ?? raw.GetIl2CppType()?.FullName ?? "";
                                    if (rName.IndexOf(refTypeFilter, StringComparison.OrdinalIgnoreCase) >= 0)
                                    {
                                        hit = true;
                                        val = SerializeIl2CppObject(raw, null, 0);
                                    }
                                }
                            }
                        }
                    }
                }
                catch { }
            }

            if (hit)
            {
                results.Add(new { path = fullPath, children = node.ChildCount, value = val });
            }

            var child = node.FirstChild;
            while (child != null && results.Count < limit && visited <= 25000)
            {
                FindRecursive(child, fullPath, refTypeFilter, nameContains, limit, ref visited, results);
                child = child.NextSibling;
            }
        }

        private object ListRegisteredReferences(string filter)
        {
            var refSet = ReferenceIdentifierSet.Instance;
            if (refSet == null) return new { error = "ReferenceIdentifierSet.Instance nulo" };

            var items = new List<object>();
            var enumerator = refSet.m_idToInfo.GetEnumerator();
            while (enumerator.MoveNext())
            {
                var info = enumerator.Current.Value;
                if (info == null) continue;
                string name = info.Name ?? "";
                if (!string.IsNullOrEmpty(filter) && name.IndexOf(filter, StringComparison.OrdinalIgnoreCase) < 0) continue;
                items.Add(new { id = info.ID, name });
                if (items.Count >= 200) break;
            }
            return new { count = items.Count, references = items };
        }

        private object ListRegisteredContexts(string filter)
        {
            var ctxSet = ContextIdentifierSet.Instance;
            if (ctxSet == null) return new { error = "ContextIdentifierSet.Instance nulo" };

            var items = new List<object>();
            var enumerator = ctxSet.m_idToInfo.GetEnumerator();
            while (enumerator.MoveNext())
            {
                var info = enumerator.Current.Value;
                if (info == null) continue;
                string name = info.Name ?? "";
                if (!string.IsNullOrEmpty(filter) && name.IndexOf(filter, StringComparison.OrdinalIgnoreCase) < 0) continue;
                items.Add(new { id = info.ID, name });
                if (items.Count >= 200) break;
            }
            return new { count = items.Count, contexts = items };
        }

        private object InspectSchema(string refName, string filter)
        {
            var refSet = ReferenceIdentifierSet.Instance;
            var propSet = PropertyIdentifierSet.Instance;
            var ctxSet = ContextIdentifierSet.Instance;
            if (refSet == null || propSet == null)
                return new { error = "IdentifierSets nao inicializados" };

            ReferenceIDInfo refInfo = null;
            var enumerator = refSet.m_idToInfo.GetEnumerator();
            while (enumerator.MoveNext())
            {
                var info = enumerator.Current.Value;
                if (info != null && string.Equals(info.Name, refName, StringComparison.OrdinalIgnoreCase))
                {
                    refInfo = info;
                    break;
                }
            }
            if (refInfo == null && !string.IsNullOrEmpty(refName))
            {
                var e2 = refSet.m_idToInfo.GetEnumerator();
                while (e2.MoveNext())
                {
                    var info = e2.Current.Value;
                    if (info != null && (info.Name ?? "").IndexOf(refName, StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        refInfo = info;
                        break;
                    }
                }
            }

            if (refInfo == null)
                return new { error = $"Reference '{refName}' nao encontrada" };

            var propList = new Il2CppSystem.Collections.Generic.List<PropertyID>();
            refInfo.GetProperties(propList);

            var props = new List<object>();
            var ctxList = new Il2CppSystem.Collections.Generic.List<ContextID>();

            for (int i = 0; i < propList.Count; i++)
            {
                var pid = propList[i];
                var pInfo = propSet.GetInfo(pid);
                string pName = pInfo?.Name ?? pid.ID.ToString();

                if (!string.IsNullOrEmpty(filter) && pName.IndexOf(filter, StringComparison.OrdinalIgnoreCase) < 0) continue;

                string kindStr = null;
                bool isList = false;
                string targetRef = null;
                try
                {
                    var bk = refInfo.GetPropertyType(pid);
                    kindStr = bk.Kind.ToString();
                    isList = bk.IsList;
                    if (bk.Reference.ID != ReferenceID.InvalidID)
                        targetRef = refSet.GetInfo(bk.Reference)?.Name ?? bk.Reference.ID.ToString();
                }
                catch { }

                List<string> contexts = null;
                try
                {
                    ctxList.Clear();
                    refInfo.GetContexts(pid, ctxList);
                    if (ctxList.Count > 0)
                    {
                        contexts = new List<string>();
                        for (int c = 0; c < ctxList.Count; c++)
                        {
                            var cInfo = ctxSet?.GetInfo(ctxList[c]);
                            contexts.Add(cInfo?.Name ?? ctxList[c].ID.ToString());
                        }
                    }
                }
                catch { }

                props.Add(new { id = pid.ID, name = pName, kind = kindStr, isList, targetRef, contexts });
            }

            return new { reference = refInfo.Name, referenceId = refInfo.ID, propertyCount = props.Count, properties = props };
        }

        private static TypedValue CreateGameDateTypedValue(string isoDate)
        {
            try
            {
                var parts = isoDate.Split('-');
                if (parts.Length == 3 &&
                    int.TryParse(parts[0], out int y) &&
                    int.TryParse(parts[1], out int m) &&
                    int.TryParse(parts[2], out int d))
                {
                    var ilDt = new Il2CppSystem.DateTime(y, m, d);
                    uint packed = GameDate.FromDateToInt(ilDt);
                    var gd = System.Runtime.CompilerServices.Unsafe.As<uint, GameDate>(ref packed);
                    return TypedValue.Create(gd);
                }
            }
            catch (Exception ex)
            {
                Plugin.Logger?.LogWarning($"[GameDate] Falha ao criar data '{isoDate}': {ex.Message}");
            }
            return TypedValue.Null;
        }

        private TypedValue ResolveContextValue(string rawVal)
        {
            if (string.IsNullOrEmpty(rawVal)) return TypedValue.Null;
            if (string.Equals(rawVal, "game", StringComparison.OrdinalIgnoreCase))
                return TypedValue.Create<Il2CppSystem.Object>(GameReference.Instance);
            if (rawVal.StartsWith("date:", StringComparison.OrdinalIgnoreCase))
                return CreateGameDateTypedValue(rawVal.Substring(5));
            if (_tvCache.TryGetValue(rawVal, out var cachedTv))
                return TypedValue.CreateCopyFrom(cachedTv);
            if (_refCache.TryGetValue(rawVal, out var cached))
                return TypedValue.Create<Il2CppSystem.Object>(cached.Obj);
            if (int.TryParse(rawVal, out var iv))
                return TypedValue.Create(iv);
            if (bool.TryParse(rawVal, out var bv))
                return TypedValue.Create(bv);
            return TypedValue.Create(rawVal);
        }

        private string ResolveAnyIdName(uint id)
        {
            try
            {
                var propSet = PropertyIdentifierSet.Instance;
                if (propSet != null && propSet.HasID(id))
                    return propSet.GetInfo(id)?.Name ?? id.ToString();
            }
            catch { }
            try
            {
                var ctxSet = ContextIdentifierSet.Instance;
                if (ctxSet != null && ctxSet.HasID(id))
                    return "ctx:" + (ctxSet.GetInfo(id)?.Name ?? id.ToString());
            }
            catch { }
            try
            {
                var refSet = ReferenceIdentifierSet.Instance;
                if (refSet != null && refSet.HasID(id))
                    return "ref:" + (refSet.GetInfo(id)?.Name ?? id.ToString());
            }
            catch { }
            // Decode 4-byte SI FourCC ASCII if printable
            byte b0 = (byte)(id & 0xFF);
            byte b1 = (byte)((id >> 8) & 0xFF);
            byte b2 = (byte)((id >> 16) & 0xFF);
            byte b3 = (byte)((id >> 24) & 0xFF);
            if (b0 >= 32 && b0 <= 126 && b1 >= 32 && b1 <= 126 && b2 >= 32 && b2 <= 126 && b3 >= 32 && b3 <= 126)
                return $"4cc:{(char)b3}{(char)b2}{(char)b1}{(char)b0} ({id})";
            return id.ToString();
        }

        private List<object> DumpRecordEntries(Record rec)
        {
            var entries = new List<object>();
            var enumerator = rec.GetEnumerator();
            while (enumerator.MoveNext())
            {
                var kv = enumerator.Current;
                uint pid = kv.Key;
                string pName = ResolveAnyIdName(pid);
                TypedValue tv = kv.Value;
                string tvHandle = (tv != null && !tv.IsNull) ? RegisterTypedValue(tv) : null;
                object val = null;
                string dataType = null;
                try
                {
                    dataType = tv?.DataType?.FullName;
                    val = SerializeTypedValue(tv, 0, false);
                }
                catch (Exception ex)
                {
                    val = new { error = ex.Message };
                }
                entries.Add(new { id = pid, name = pName, dataType, tvHandle, value = val });
            }
            return entries;
        }

        private object InspectRecord(string refHandle, string tvHandle)
        {
            Record rec = null;
            string sourceType = null;
            if (!string.IsNullOrEmpty(tvHandle) && _tvCache.TryGetValue(tvHandle, out var tv))
            {
                var raw = tv?.Get();
                rec = raw?.TryCast<Record>();
                sourceType = raw?.GetIl2CppType()?.FullName ?? tv?.DataType?.FullName;
            }
            else if (!string.IsNullOrEmpty(refHandle) && _refCache.TryGetValue(refHandle, out var cached))
            {
                rec = cached.Obj?.TryCast<Record>();
                sourceType = cached.TypeName;
            }
            else
            {
                return new { ok = false, error = "Informe ref ou tv valido" };
            }

            if (rec == null)
                return new { ok = false, error = $"Objeto ({sourceType}) nao e SI.Core.Record" };

            var entries = DumpRecordEntries(rec);
            return new
            {
                ok = true,
                refHandle,
                tvHandle,
                type = sourceType,
                count = entries.Count,
                entries
            };
        }

        private class RecordFieldSpec
        {
            public string propName { get; set; }
            public uint? propId { get; set; }
            public string type { get; set; } // int, long, bool, string, ref, tv, null
            public string value { get; set; }
        }

        private class SendEventRequest
        {
            public string eventName { get; set; }
            public uint? eventId { get; set; }
            public string targetRef { get; set; }
            public string tvHandle { get; set; }
            public string dataType { get; set; } // null, int, long, string, bool, ref, record
            public string dataValue { get; set; }
            public string baseRecordRef { get; set; }
            public List<RecordFieldSpec> recordFields { get; set; }
        }

        private TypedValue BuildTypedValueFromSpec(string type, string value)
        {
            switch ((type ?? "null").ToLowerInvariant())
            {
                case "int": return TypedValue.Create(int.Parse(value));
                case "long": return TypedValue.Create(long.Parse(value));
                case "uint": return TypedValue.Create(uint.Parse(value));
                case "bool": return TypedValue.Create(bool.Parse(value));
                case "string": return TypedValue.Create(value ?? "");
                case "ref":
                    if (_refCache.TryGetValue(value ?? "", out var refObj))
                        return TypedValue.Create<Il2CppSystem.Object>(refObj.Obj);
                    return TypedValue.Null;
                case "date":
                    return CreateGameDateTypedValue(value ?? "");
                case "tv":
                    if (_tvCache.TryGetValue(value ?? "", out var tvObj))
                        return TypedValue.CreateCopyFrom(tvObj);
                    return TypedValue.Null;
                default:
                    return TypedValue.Null;
            }
        }

        private object HandleSendEvent(string jsonBody)
        {
            var req = JsonSerializer.Deserialize<SendEventRequest>(jsonBody);
            if (req == null) return new { ok = false, error = "JSON invalido" };

            var interop = GetInterop();
            if (interop == null) return new { ok = false, error = "GameInteropSubsystem indisponivel" };

            uint eid = 0;
            if (req.eventId.HasValue)
            {
                eid = req.eventId.Value;
            }
            else if (!string.IsNullOrEmpty(req.eventName))
            {
                if (Enum.TryParse<InteropEventIDs>(req.eventName, true, out var parsedEnum))
                    eid = (uint)parsedEnum;
                else
                    return new { ok = false, error = $"InteropEventIDs '{req.eventName}' desconhecido" };
            }
            else
            {
                return new { ok = false, error = "Informe eventName ou eventId" };
            }

            InteropReference target = null;
            if (!string.IsNullOrEmpty(req.targetRef))
            {
                if (string.Equals(req.targetRef, "game", StringComparison.OrdinalIgnoreCase))
                    target = GameReference.Instance;
                else if (_refCache.TryGetValue(req.targetRef, out var cached))
                    target = cached.Obj?.TryCast<InteropReference>();
                else
                    return new { ok = false, error = $"targetRef '{req.targetRef}' nao encontrado no cache" };
            }

            TypedValue payload = TypedValue.Null;
            if (!string.IsNullOrEmpty(req.tvHandle))
            {
                if (_tvCache.TryGetValue(req.tvHandle, out var cachedTv))
                    payload = TypedValue.CreateCopyFrom(cachedTv);
                else
                    return new { ok = false, error = $"tvHandle '{req.tvHandle}' nao encontrado no cache" };
            }
            else if (string.Equals(req.dataType, "record", StringComparison.OrdinalIgnoreCase) || !string.IsNullOrEmpty(req.baseRecordRef) || (req.recordFields != null && req.recordFields.Count > 0))
            {
                var dynRef = new DynamicReference();
                if (!string.IsNullOrEmpty(req.baseRecordRef) && _refCache.TryGetValue(req.baseRecordRef, out var baseCached))
                {
                    var baseRec = baseCached.Obj?.TryCast<Record>();
                    if (baseRec != null)
                    {
                        var en = baseRec.GetEnumerator();
                        while (en.MoveNext())
                        {
                            var kv = en.Current;
                            TypedValue copied = (kv.Value != null && !kv.Value.IsNull) ? TypedValue.CreateCopyFrom(kv.Value) : TypedValue.Null;
                            dynRef[kv.Key] = copied;
                        }
                    }
                }

                if (req.recordFields != null)
                {
                    var propSet = PropertyIdentifierSet.Instance;
                    foreach (var f in req.recordFields)
                    {
                        uint pid = 0;
                        if (f.propId.HasValue)
                            pid = f.propId.Value;
                        else if (!string.IsNullOrEmpty(f.propName) && propSet != null)
                        {
                            var span = Il2CppSystem.MemoryExtensions.AsSpan(f.propName);
                            pid = propSet.GetID(span).ID;
                        }
                        if (pid != 0)
                        {
                            dynRef[pid] = BuildTypedValueFromSpec(f.type, f.value);
                        }
                    }
                }

                payload = TypedValue.Create<Il2CppSystem.Object>(dynRef);
            }
            else if (!string.IsNullOrEmpty(req.dataType))
            {
                payload = BuildTypedValueFromSpec(req.dataType, req.dataValue);
            }

            interop.SendEvent(eid, target, payload);
            Plugin.Logger?.LogInfo($"[SendEvent] Enviado {((InteropEventIDs)eid)} para {req.targetRef ?? "null"}");

            return new
            {
                ok = true,
                eventId = eid,
                eventName = ((InteropEventIDs)eid).ToString(),
                targetRef = req.targetRef
            };
        }

        private object QueryBindingSync(string refHandle, string propPath, Dictionary<string, string> contexts, bool cacheTv, int timeoutMs)
        {
            if (string.IsNullOrEmpty(propPath))
                return new { error = "Parametro 'path' obrigatorio" };

            if (!_queryGate.Wait(Math.Max(timeoutMs, 5000)))
                return new { ok = false, timeout = true, error = "Bridge ocupado com outra consulta" };

            try
            {
                var tcs = new TaskCompletionSource<object>(TaskCreationOptions.RunContinuationsAsynchronously);
                string tempContainerName = null;
                Bindings.Key tempContainerKey = default;
                Bindings.Key boundKey = default;
                Bindings.ValueChangedCallback cb = null;
                int fired = 0;
                int cleanedUp = 0;

                void ScheduleCleanup(bool unbindIfUnfired)
                {
                    if (Interlocked.Exchange(ref cleanedUp, 1) != 0) return;
                    var capturedCb = cb;
                    var capturedBound = boundKey;
                    var capturedContainer = tempContainerKey;
                    var hasContainer = tempContainerName != null;
                    _mainThreadQueue.Enqueue(() =>
                    {
                        try
                        {
                            var b = GetBindings();
                            if (b != null)
                            {
                                // SEMPRE UnbindOneShot (apenas se nao disparou) ANTES de Remove container!
                                if (unbindIfUnfired && Volatile.Read(ref fired) == 0 && capturedCb != null && capturedBound.IsValid())
                                    try { b.UnbindOneShot(ref capturedBound, capturedCb); } catch { }
                                if (hasContainer && capturedContainer.IsValid())
                                    try { b.Remove(ref capturedContainer); } catch { }
                            }
                        }
                        catch { }
                        // Mantem referencia forte ao delegate ate apos a limpeza
                        GC.KeepAlive(capturedCb);
                    });
                }

                _mainThreadQueue.Enqueue(() =>
                {
                    try
                    {
                        var bindings = GetBindings();
                        if (bindings == null)
                        {
                            tcs.TrySetResult(new { error = "BindingSubsystem indisponivel" });
                            return;
                        }

                        Il2CppSystem.Object targetObj = null;
                        if (!string.IsNullOrEmpty(refHandle))
                        {
                            if (string.Equals(refHandle, "game", StringComparison.OrdinalIgnoreCase))
                                targetObj = GameReference.Instance;
                            else if (_refCache.TryGetValue(refHandle, out var cached) && cached.Obj != null && cached.Obj.Pointer != IntPtr.Zero)
                                targetObj = cached.Obj;
                            else
                            {
                                tcs.TrySetResult(new { error = $"Handle '{refHandle}' nao encontrado ou expirado no cache" });
                                return;
                            }
                        }

                        cb = DelegateSupport.ConvertDelegate<Bindings.ValueChangedCallback>(
                            new Action<Bindings.Key, TypedValue>((k, tv) =>
                            {
                                if (Interlocked.Exchange(ref fired, 1) != 0) return;
                                try
                                {
                                    var serialized = SerializeTypedValue(tv, 0, cacheTv);
                                    string tvHandle = cacheTv ? RegisterTypedValue(tv) : null;
                                    tcs.TrySetResult(new { ok = true, refHandle, path = propPath, tvHandle, value = serialized });
                                }
                                catch (Exception ex)
                                {
                                    tcs.TrySetResult(new { ok = false, error = ex.Message });
                                }
                                finally
                                {
                                    ScheduleCleanup(false);
                                }
                            }));

                        if (targetObj != null)
                        {
                            tempContainerName = $"_fma_{_nextQueryId++}";
                            var cSpan = Il2CppSystem.MemoryExtensions.AsSpan(tempContainerName);
                            tempContainerKey = bindings.Create(ref cSpan, Bindings.NodeFlags.Temporary);

                            if (contexts != null)
                            {
                                foreach (var kv in contexts)
                                {
                                    var kSpan = Il2CppSystem.MemoryExtensions.AsSpan(kv.Key);
                                    bindings.Set(ref tempContainerKey, ref kSpan, ResolveContextValue(kv.Value), Bindings.NodeFlags.Temporary, Bindings.SetFlags.Default);
                                }
                            }

                            var tSpan = Il2CppSystem.MemoryExtensions.AsSpan("_t");
                            var targetKey = bindings.Set(ref tempContainerKey, ref tSpan, TypedValue.Create<Il2CppSystem.Object>(targetObj), Bindings.NodeFlags.Temporary, Bindings.SetFlags.Default);

                            var relSpan = Il2CppSystem.MemoryExtensions.AsSpan(propPath);
                            boundKey = bindings.BindOneShot(ref targetKey, ref relSpan, _callbackOwner, cb);
                        }
                        else
                        {
                            var fullSpan = Il2CppSystem.MemoryExtensions.AsSpan(propPath);
                            var existingKey = Bindings.MakeKey(ref fullSpan);
                            if (bindings.Exists(ref existingKey))
                            {
                                var existing = bindings.Get(ref existingKey);
                                if (existing != null && !existing.IsNull)
                                {
                                    string tvHandle = cacheTv ? RegisterTypedValue(existing) : null;
                                    tcs.TrySetResult(new { ok = true, path = propPath, cached = true, tvHandle, value = SerializeTypedValue(existing, 0, cacheTv) });
                                    return;
                                }
                            }
                            boundKey = bindings.BindOneShot(ref fullSpan, _callbackOwner, cb);
                        }
                    }
                    catch (Exception ex)
                    {
                        tcs.TrySetResult(new { ok = false, error = ex.Message, type = ex.GetType().Name });
                        ScheduleCleanup(true);
                    }
                });

                if (tcs.Task.Wait(timeoutMs))
                    return tcs.Task.GetAwaiter().GetResult();

                ScheduleCleanup(true);
                return new { ok = false, timeout = true, refHandle, path = propPath };
            }
            finally
            {
                _queryGate.Release();
            }
        }

        private class BatchItem
        {
            public string id { get; set; }
            public string @ref { get; set; }
            public string path { get; set; }
            public Dictionary<string, string> ctx { get; set; }
            public bool cacheTv { get; set; }
        }

        private class PendingBatchSlot
        {
            public Bindings.Key BoundKey;
            public Bindings.ValueChangedCallback Callback;
            public int Fired;
        }

        private object HandleBatchQuery(string jsonBody)
        {
            var items = JsonSerializer.Deserialize<List<BatchItem>>(jsonBody);
            if (items == null || items.Count == 0)
                return new { ok = false, error = "Lista vazia" };

            if (!_queryGate.Wait(8000))
                return new { ok = false, error = "Bridge ocupado com outra consulta" };

            try
            {
                int timeoutMs = 4500;
                var results = new ConcurrentDictionary<string, object>();
                var remaining = items.Count;
                var doneEvent = new ManualResetEventSlim(false);
                int batchClosed = 0;

                // Mantidos vivos fortemente ate apos toda a limpeza ordenada (Unbind -> Remove)
                var slots = new List<PendingBatchSlot>();
                var containerKeys = new List<Bindings.Key>();

                _mainThreadQueue.Enqueue(() =>
                {
                    var bindings = GetBindings();
                    if (bindings == null)
                    {
                        doneEvent.Set();
                        return;
                    }

                    var refRootKeys = new Dictionary<string, Bindings.Key>();

                    foreach (var item in items)
                    {
                        string keyId = item.id ?? $"{item.@ref}:{item.path}";
                        bool cacheTv = item.cacheTv;
                        try
                        {
                            Il2CppSystem.Object targetObj = null;
                            if (!string.IsNullOrEmpty(item.@ref))
                            {
                                if (string.Equals(item.@ref, "game", StringComparison.OrdinalIgnoreCase))
                                    targetObj = GameReference.Instance;
                                else if (_refCache.TryGetValue(item.@ref, out var cached) && cached.Obj != null && cached.Obj.Pointer != IntPtr.Zero)
                                    targetObj = cached.Obj;
                            }

                            var slot = new PendingBatchSlot();
                            slot.Callback = DelegateSupport.ConvertDelegate<Bindings.ValueChangedCallback>(
                                new Action<Bindings.Key, TypedValue>((k, tv) =>
                                {
                                    if (Interlocked.Exchange(ref slot.Fired, 1) != 0) return;
                                    if (Volatile.Read(ref batchClosed) != 0) return;
                                    try { results[keyId] = SerializeTypedValue(tv, 0, cacheTv); }
                                    catch (Exception ex) { results[keyId] = new { error = ex.Message }; }
                                    if (Interlocked.Decrement(ref remaining) <= 0)
                                        try { doneEvent.Set(); } catch { }
                                }));

                            if (targetObj != null)
                            {
                                string groupKey = item.@ref;
                                if (item.ctx != null && item.ctx.Count > 0)
                                    foreach (var kv in item.ctx) groupKey += $"|{kv.Key}={kv.Value}";

                                if (!refRootKeys.TryGetValue(groupKey, out var targetKey))
                                {
                                    string cName = $"_fmab_{_nextQueryId++}";
                                    var cSpan = Il2CppSystem.MemoryExtensions.AsSpan(cName);
                                    var cKey = bindings.Create(ref cSpan, Bindings.NodeFlags.Temporary);
                                    containerKeys.Add(cKey);

                                    if (item.ctx != null)
                                    {
                                        foreach (var kv in item.ctx)
                                        {
                                            var kSpan = Il2CppSystem.MemoryExtensions.AsSpan(kv.Key);
                                            bindings.Set(ref cKey, ref kSpan, ResolveContextValue(kv.Value), Bindings.NodeFlags.Temporary, Bindings.SetFlags.Default);
                                        }
                                    }

                                    var tSpan = Il2CppSystem.MemoryExtensions.AsSpan("_t");
                                    targetKey = bindings.Set(ref cKey, ref tSpan, TypedValue.Create<Il2CppSystem.Object>(targetObj), Bindings.NodeFlags.Temporary, Bindings.SetFlags.Default);
                                    refRootKeys[groupKey] = targetKey;
                                }

                                var relSpan = Il2CppSystem.MemoryExtensions.AsSpan(item.path);
                                slot.BoundKey = bindings.BindOneShot(ref targetKey, ref relSpan, _callbackOwner, slot.Callback);
                                slots.Add(slot);
                            }
                            else
                            {
                                var fullSpan = Il2CppSystem.MemoryExtensions.AsSpan(item.path);
                                slot.BoundKey = bindings.BindOneShot(ref fullSpan, _callbackOwner, slot.Callback);
                                slots.Add(slot);
                            }
                        }
                        catch (Exception ex)
                        {
                            results[keyId] = new { error = ex.Message };
                            if (Interlocked.Decrement(ref remaining) <= 0)
                                try { doneEvent.Set(); } catch { }
                        }
                    }
                });

                doneEvent.Wait(timeoutMs);
                Interlocked.Exchange(ref batchClosed, 1);

                // Limpeza estritamente ORDENADA na Main Thread:
                // 1) UnbindOneShot APENAS nos slots que NAO dispararam
                // 2) Remove containers temporarios DEPOIS de todos os unbinds
                var cleanupDone = new ManualResetEventSlim(false);
                _mainThreadQueue.Enqueue(() =>
                {
                    try
                    {
                        var bindings = GetBindings();
                        if (bindings != null)
                        {
                            foreach (var slot in slots)
                            {
                                if (Volatile.Read(ref slot.Fired) == 0 && slot.Callback != null && slot.BoundKey.IsValid())
                                {
                                    try { bindings.UnbindOneShot(ref slot.BoundKey, slot.Callback); } catch { }
                                }
                            }
                            foreach (var ck in containerKeys)
                            {
                                var localKey = ck;
                                if (localKey.IsValid())
                                {
                                    try { bindings.Remove(ref localKey); } catch { }
                                }
                            }
                        }
                    }
                    finally
                    {
                        GC.KeepAlive(slots);
                        cleanupDone.Set();
                    }
                });

                cleanupDone.Wait(2000);
                doneEvent.Dispose();
                cleanupDone.Dispose();

                return new { ok = true, completed = results.Count, total = items.Count, results };
            }
            finally
            {
                _queryGate.Release();
            }
        }

        private static Dictionary<string, string> ParseCtxSpec(string ctxSpec)
        {
            if (string.IsNullOrEmpty(ctxSpec)) return null;
            var dict = new Dictionary<string, string>();
            foreach (var pair in ctxSpec.Split(',', StringSplitOptions.RemoveEmptyEntries))
            {
                var kv = pair.Split('=', 2);
                if (kv.Length == 2) dict[kv[0].Trim()] = kv[1].Trim();
            }
            return dict.Count > 0 ? dict : null;
        }

        private static Dictionary<string, string> ParseQuery(string queryString)
        {
            var dict = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            if (string.IsNullOrEmpty(queryString)) return dict;
            var q = queryString.TrimStart('?');
            foreach (var part in q.Split('&', StringSplitOptions.RemoveEmptyEntries))
            {
                var kv = part.Split('=', 2);
                string k = Uri.UnescapeDataString(kv[0]);
                string v = kv.Length > 1 ? Uri.UnescapeDataString(kv[1]) : "";
                dict[k] = v;
            }
            return dict;
        }

        private static void WriteJson(HttpListenerResponse resp, object obj)
        {
            string json = JsonSerializer.Serialize(obj, new JsonSerializerOptions { WriteIndented = false });
            byte[] bytes = Encoding.UTF8.GetBytes(json);
            resp.ContentType = "application/json; charset=utf-8";
            resp.ContentLength64 = bytes.Length;
            resp.OutputStream.Write(bytes, 0, bytes.Length);
            resp.Close();
        }
    }
}
