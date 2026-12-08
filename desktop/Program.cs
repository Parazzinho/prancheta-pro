using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net.Http;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace FM27Assistant
{
    internal static class Program
    {
        [STAThread]
        static void Main()
        {
            ApplicationConfiguration.Initialize();
            Application.Run(new MainForm());
        }
    }

    internal sealed class MainForm : Form
    {
        private const string AppUrl = "http://127.0.0.1:3827/";
        private const string ReadyUrl = "http://127.0.0.1:3827/api/installer/status";

        private WebView2? _webView;
        private Process? _backendProcess;
        private Label _loadingLabel;

        [DllImport("dwmapi.dll")]
        private static extern int DwmSetWindowAttribute(IntPtr hwnd, int attr, ref int attrValue, int attrSize);

        public MainForm()
        {
            Text = "Prancheta PRO — Inteligência Tática";
            Width = 1380;
            Height = 860;
            MinimumSize = new Size(1024, 680);
            StartPosition = FormStartPosition.CenterScreen;
            BackColor = Color.FromArgb(9, 13, 22);
            try
            {
                if (!string.IsNullOrEmpty(Environment.ProcessPath))
                    Icon = Icon.ExtractAssociatedIcon(Environment.ProcessPath);
            }
            catch { }

            _loadingLabel = new Label
            {
                Text = "Iniciando Prancheta PRO...",
                ForeColor = Color.FromArgb(148, 163, 184),
                BackColor = Color.FromArgb(9, 13, 22),
                Font = new Font("Segoe UI", 12, FontStyle.Bold),
                Dock = DockStyle.Fill,
                TextAlign = ContentAlignment.MiddleCenter
            };
            Controls.Add(_loadingLabel);

            HandleCreated += (_, _) => EnableDarkTitleBar();
            Shown += async (_, _) => await InitializeAppAsync();
            FormClosing += (_, _) => StopBackend();
        }

        private void EnableDarkTitleBar()
        {
            try
            {
                int dark = 1;
                DwmSetWindowAttribute(Handle, 20, ref dark, sizeof(int));
            }
            catch { }
        }

        private async Task InitializeAppAsync()
        {
            try
            {
                await EnsureBackendRunningAsync();

                string userDataDir = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "FM27Assistant",
                    "WebView2"
                );
                Directory.CreateDirectory(userDataDir);

                var env = await CoreWebView2Environment.CreateAsync(null, userDataDir);
                _webView = new WebView2
                {
                    Dock = DockStyle.Fill,
                    DefaultBackgroundColor = Color.FromArgb(9, 13, 22)
                };

                Controls.Add(_webView);
                _webView.BringToFront();

                await _webView.EnsureCoreWebView2Async(env);
                _webView.CoreWebView2.Settings.AreDefaultContextMenusEnabled = false;
                _webView.CoreWebView2.Settings.AreDevToolsEnabled = false;
                _webView.CoreWebView2.Settings.IsStatusBarEnabled = false;
                _webView.CoreWebView2.Navigate(AppUrl);
                _loadingLabel.Visible = false;
            }
            catch (Exception ex)
            {
                _loadingLabel.Text = $"Falha ao iniciar o Prancheta PRO:\n{ex.Message}\n\nVerifique se o Microsoft Edge WebView2 Runtime está instalado.";
            }
        }

        private async Task EnsureBackendRunningAsync()
        {
            using var http = new HttpClient { Timeout = TimeSpan.FromMilliseconds(900) };
            if (await IsBackendUpAsync(http))
                return;

            string baseDir = AppContext.BaseDirectory;
            string coreExe = Path.Combine(baseDir, "fm27-core.exe");

            if (!File.Exists(coreExe))
            {
                throw new FileNotFoundException($"Motor local não encontrado: {coreExe}");
            }

            var psi = new ProcessStartInfo
            {
                FileName = coreExe,
                WorkingDirectory = baseDir,
                UseShellExecute = false,
                CreateNoWindow = true,
                WindowStyle = ProcessWindowStyle.Hidden
            };

            _backendProcess = Process.Start(psi);

            for (int i = 0; i < 40; i++)
            {
                await Task.Delay(250);
                if (await IsBackendUpAsync(http))
                    return;
                if (_backendProcess != null && _backendProcess.HasExited)
                    throw new Exception($"O motor local encerrou inesperadamente (código {_backendProcess.ExitCode}).");
            }

            throw new TimeoutException("O motor local demorou demais para responder na porta 3827.");
        }

        private static async Task<bool> IsBackendUpAsync(HttpClient http)
        {
            try
            {
                using var resp = await http.GetAsync(ReadyUrl);
                return resp.IsSuccessStatusCode;
            }
            catch
            {
                return false;
            }
        }

        private void StopBackend()
        {
            try
            {
                if (_backendProcess != null && !_backendProcess.HasExited)
                {
                    _backendProcess.Kill(entireProcessTree: true);
                    _backendProcess.Dispose();
                    _backendProcess = null;
                }
            }
            catch { }
        }
    }
}
