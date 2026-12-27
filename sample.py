"""Windows x64 pool and desktop CPU sampler. Python 3.10+, standard library only."""
import argparse
import csv
import ctypes as c
import os
import struct
import time
from ctypes import wintypes as w

def pool():
    buf = c.create_string_buffer(4 * 1024 * 1024)
    status = c.windll.ntdll.NtQuerySystemInformation(22, buf, len(buf), None)
    if status:
        raise OSError(f"SystemPoolTagInformation failed: {status:#x}")
    count = struct.unpack_from("<I", buf)[0]
    if 8 + 40 * count > len(buf):
        raise ValueError("Unexpected SYSTEM_POOLTAG layout")
    for i in range(count):
        tag, alloc, free, size = struct.unpack_from("<4s20xIIQ", buf, 8 + 40*i)
        if tag == b"Efsm":
            return size, alloc, free
    raise RuntimeError("Efsm absent. No zero value inferred.")

class Process(c.Structure):
    _fields_ = [(n,w.DWORD) for n in ("size","usage","pid")] + [
        ("heap",c.c_size_t),("module",w.DWORD),("threads",w.DWORD),
        ("parent",w.DWORD),("priority",w.LONG),("flags",w.DWORD),("name",w.WCHAR*260)]

def cpu():
    k = c.windll.kernel32
    k.CreateToolhelp32Snapshot.restype = k.OpenProcess.restype = w.HANDLE
    k.CloseHandle.argtypes = [w.HANDLE]
    k.GetProcessTimes.argtypes = [w.HANDLE] + [c.POINTER(c.c_ulonglong)]*4
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [w.HANDLE,c.POINTER(Process)]
    snap = k.CreateToolhelp32Snapshot(2,0)
    if snap == c.c_void_p(-1).value:
        raise c.WinError()
    result = {}
    try:
        p = Process()
        p.size = c.sizeof(p)
        more = k.Process32FirstW(snap,c.byref(p))
        while more:
            if p.name.lower() == "chatgpt.exe":
                h = k.OpenProcess(0x1000,0,p.pid)
                if not h:
                    raise c.WinError()
                try:
                    times = [c.c_ulonglong() for _ in range(4)]
                    if not k.GetProcessTimes(h,*[c.byref(x) for x in times]):
                        raise c.WinError()
                    result[p.pid,times[0].value] = (times[2].value+times[3].value)/1e7
                finally:
                    k.CloseHandle(h)
            more = k.Process32NextW(snap,c.byref(p))
    finally:
        k.CloseHandle(snap)
    if not result:
        raise RuntimeError("No ChatGPT.exe process found")
    return result

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("output")
    ap.add_argument("--seconds",type=int,default=600)
    ap.add_argument("--interval",type=int,default=5)
    a = ap.parse_args()
    if os.name != "nt" or c.sizeof(c.c_void_p)!=8 or min(a.seconds,a.interval)<1:
        ap.error("Requires 64-bit Windows Python and positive durations")
    start = time.monotonic()
    prev = None
    with open(a.output,"x",newline="",encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(["elapsed_s","efsm_bytes","allocations","frees","processes","cpu_pct_capacity"])
        for due in range(0,a.seconds+1,a.interval):
            time.sleep(max(0,start+due-time.monotonic()))
            size,alloc,free = pool()
            cur = cpu()
            now = time.monotonic()
            pct = ""
            if prev and prev.keys()==cur.keys():
                pct = round(100*sum(cur[k]-prev[k] for k in cur)/(now-last)/os.cpu_count(),4)
            writer.writerow([round(now-start,3),size,alloc,free,len(cur),pct])
            f.flush()
            prev,last = cur,now

if __name__=="__main__":
    main()

