import ctypes
import os
import struct
from pathlib import Path

root = Path("/job/scratch")
package = root / "packages"
pointer = ctypes.c_void_p

def load(path):
    return ctypes.CDLL(str(package / path), mode=os.RTLD_NOW | os.RTLD_LOCAL)

for path in (
    "mongodb.libmongocrypt/1.12.0/709850c9a706-libmongocrypt.so",
    "mongodb.driver.encryption/3.14.1/06a5dcb1bd2b-libmongocrypt.so",
):
    crypt = load(path)
    crypt.mongocrypt_version.restype = ctypes.c_char_p
    crypt.mongocrypt_new.restype = pointer
    crypt.mongocrypt_destroy.argtypes = [pointer]
    context = crypt.mongocrypt_new()
    version = crypt.mongocrypt_version(None)
    assert context and version
    crypt.mongocrypt_destroy(context)
    print(path, "reported", version.decode(), "and created and destroyed a handle")

viewer_path = os.environ.get("NU_GET_VIEWER_SMOKE_FILE", "diffengine/21.2.2/8c9cc59472ba-libdiffengine_viewer.so")
viewer = load(viewer_path)
assert viewer.deview_version() == 13
print(viewer_path, "DiffEngine viewer ABI version", viewer.deview_version())

git = load("libgit2sharp.nativebinaries/2.0.324/b7d3970367f2-libgit2-5853918.so")
major, minor, revision = ctypes.c_int(), ctypes.c_int(), ctypes.c_int()
assert git.git_libgit2_init() > 0
assert git.git_libgit2_version(ctypes.byref(major), ctypes.byref(minor), ctypes.byref(revision)) == 0
assert (major.value, minor.value, revision.value) == (1, 8, 6)
assert git.git_libgit2_shutdown() == 0
print("libgit2 1.8.6 initialization, version and shutdown passed")

magick_path = os.environ.get("NU_GET_MAGICK_SMOKE_FILE", "magick.net-q16-anycpu/15.1.2/03d854c72964-Magick.Native-Q16-x64.dll.so")
magick = load(magick_path)
magick.Environment_Initialize()
magick.MagickSettings_Create.restype = pointer
magick.MagickSettings_Dispose.argtypes = [pointer]
magick.MagickImage_ReadBlob.argtypes = [pointer, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.POINTER(pointer)]
magick.MagickImage_ReadBlob.restype = pointer
magick.MagickImage_Dispose.argtypes = [pointer]
magick.MagickImage_Width_Get.argtypes = [pointer]
magick.MagickImage_Width_Get.restype = ctypes.c_size_t
magick.MagickImage_Height_Get.argtypes = [pointer]
magick.MagickImage_Height_Get.restype = ctypes.c_size_t
fixture = root / "magick-net-release/tests/Magick.NET.Tests/Images/Red.png"
png = fixture.read_bytes()
size = struct.unpack(">II", png[16:24])
settings, error = magick.MagickSettings_Create(), pointer()
image = magick.MagickImage_ReadBlob(settings, png, 0, len(png), ctypes.byref(error))
assert image and not error
assert (magick.MagickImage_Width_Get(image), magick.MagickImage_Height_Get(image)) == size
magick.MagickImage_Dispose(image)
magick.MagickSettings_Dispose(settings)
print(magick_path, "Magick.Native decoded Red.png at", *size)
