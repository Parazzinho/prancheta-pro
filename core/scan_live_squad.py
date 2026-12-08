import ctypes
from ctypes import wintypes
import re
import base64
import json

pid = 9228
kernel32 = ctypes.windll.kernel32
PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010
handle = kernel32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)

class MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [
        ('BaseAddress', ctypes.c_void_p),
        ('AllocationBase', ctypes.c_void_p),
        ('AllocationProtect', wintypes.DWORD),
        ('RegionSize', ctypes.c_size_t),
        ('State', wintypes.DWORD),
        ('Protect', wintypes.DWORD),
        ('Type', wintypes.DWORD),
    ]

MEM_COMMIT = 0x1000
PAGE_READWRITE = 0x04

mbi = MEMORY_BASIC_INFORMATION()
addr = 0
players_found = {}

# Target patterns:
# 1. Base64 strings that decode to "Clique para ver o perfil de"
# 2. Or direct regex search for bytes \x02[Name]\x01\x00\x00\x00

while kernel32.VirtualQueryEx(handle, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
    base = mbi.BaseAddress or 0
    size = mbi.RegionSize
    addr = base + size

    if mbi.State == MEM_COMMIT and (mbi.Protect in [PAGE_READWRITE, 0x20, 0x40]):
        if 0 < size <= 16 * 1024 * 1024:
            buf = ctypes.create_string_buffer(size)
            bytes_read = ctypes.c_size_t(0)
            if kernel32.ReadProcessMemory(handle, ctypes.c_void_p(base), buf, size, ctypes.byref(bytes_read)):
                raw = buf.raw[:bytes_read.value]
                
                # Check for base64 blocks
                if b'DbGlxdWU' in raw or b'Q2xpcXVl' in raw:
                    for b64_match in re.finditer(b'([A-Za-z0-9+/=]{40,120})', raw):
                        chunk = b64_match.group(1)
                        # Pad to multiple of 4
                        pad = len(chunk) % 4
                        if pad != 0:
                            chunk += b'=' * (4 - pad)
                        try:
                            dec = base64.b64decode(chunk).decode('utf-8', errors='ignore')
                            if 'Clique para ver o perfil de ' in dec:
                                full_name = dec.split('Clique para ver o perfil de ')[1].strip()
                                # Clean up trailing control chars
                                full_name = re.split(r'[\x00-\x1f\r\n\t]', full_name)[0].strip()
                                if 3 < len(full_name) < 40 and full_name not in players_found:
                                    players_found[full_name] = {
                                        "name": full_name,
                                        "address": hex(base + b64_match.start())
                                    }
                        except Exception:
                            pass

    if addr > 0x7FFFFFFF0000:
        break

print(f"=== SUCESSO: {len(players_found)} JOGADORES REAIS ENCONTRADOS NA MEMÓRIA DO FM27 ===")
for p in sorted(players_found.keys()):
    print(f" - {p}")
