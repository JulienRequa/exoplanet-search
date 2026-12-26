"""is_net on real exception types, old and new. Usage: python net_test.py PATCHED.py"""
import sys, os, importlib.util, socket, ssl, http.client, urllib.error, json
sys.path[:0] = [os.path.expanduser("~/code/exoplanet-search/scripts")]; os.chdir(os.path.expanduser("~/code/exoplanet-search"))
def mod(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
O, N = mod("o", "scripts/eb_run.py"), mod("n", sys.argv[1])
import requests, astroquery.exceptions as A
def reply(c):
    r = requests.Response(); r.status_code = c; return requests.exceptions.HTTPError(f"{c} reply", response=r)
def chained():
    try:
        try: raise requests.exceptions.ConnectionError("Connection aborted.")
        except Exception as x: raise ValueError("no table") from x
    except Exception as y: return y
net = [A.RemoteServiceError("Request failed.  If this problem persists, please notify archive[at]stsci.edu."), A.TimeoutError("Timeout limit of 600 exceeded."),
       requests.exceptions.ReadTimeout("read"), requests.exceptions.ChunkedEncodingError("broken"), requests.exceptions.ConnectionError("Connection aborted."),
       reply(500), reply(503), reply(429), urllib.error.URLError("no route"), urllib.error.HTTPError("u", 500, "Server Error", {}, None), http.client.RemoteDisconnected("closed"),
       ConnectionResetError("reset"), socket.timeout("t"), socket.gaierror("name"), ssl.SSLError("eof"), chained()]
bug = [ValueError("bad shape"), KeyError("RA_OBJ"), ZeroDivisionError("x"), IndexError("i"), FileNotFoundError("f"), MemoryError(), OSError("Empty or corrupt FITS file"),
       json.JSONDecodeError("Expecting value", "", 0), reply(404), urllib.error.HTTPError("u", 404, "Not Found", {}, None)]
for want, L in ((True, net), (False, bug)):
    for e in L:
        g = N.is_net(e); print("OK " if g == want else "BAD", "network" if g else "error  ", f"(before: {'network' if O.is_net(e) else 'error'})", type(e).__name__, str(e)[:45]); assert g == want
