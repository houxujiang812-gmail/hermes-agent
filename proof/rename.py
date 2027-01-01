import sys
import comtypes
from comtypes import GUID
from pycaw.pycaw import AudioUtilities
from pycaw.api.mmdeviceapi.depend.structures import PROPERTYKEY, PROPVARIANT
e = AudioUtilities.GetDeviceEnumerator()
d = e.GetDefaultAudioEndpoint(1, 0)
st = d.OpenPropertyStore(2)
k = PROPERTYKEY(); k.fmtid = GUID("{a45c254e-df1c-4efd-8020-67d146a850e0}"); k.pid = 2
print("was", st.GetValue(comtypes.byref(k)).GetValue() if hasattr(PROPVARIANT, "GetValue") else "")
v = PROPVARIANT(); v.vt = 31; v.union.pwszVal = sys.argv[1]
st.SetValue(comtypes.byref(k), comtypes.byref(v)); st.Commit()
print("renamed")
