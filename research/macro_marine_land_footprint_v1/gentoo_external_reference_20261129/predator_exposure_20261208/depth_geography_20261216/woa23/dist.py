import ctypes as C, ctypes.util, numpy as np
def dists(lat,lon,x,y):
    out=np.full(len(x),np.inf);sel=np.flatnonzero(abs(x-lat)<1.5)
    try:
        from pyproj import Geod
        out[sel]=Geod(ellps='WGS84').inv(np.full(len(sel),lon),np.full(len(sel),lat),y[sel],x[sel])[2]/1000
    except ImportError:
        lib=C.CDLL(C.util.find_library('proj'))
        geod=(C.c_double*256)();buf=C.c_double();f=C.c_double
        lib.geod_init.restype=lib.geod_inverse.restype=None
        lib.geod_init(geod,f(6378137),f(1/298.257223563))
        for i in sel:
            lib.geod_inverse(geod,f(lat),f(lon),f(x[i]),f(y[i]),C.byref(buf),None,None)
            out[i]=buf.value/1000
    return out
