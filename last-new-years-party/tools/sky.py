"""Clamps the sun disc in the HDRI (the DirectionalLight supplies it) so image lighting has no fireflies. usage: sky.py in.hdr"""
import bpy, sys, os, numpy as np
im = bpy.data.images.load(os.path.abspath(sys.argv[-1])); a = np.array(im.pixels[:], np.float32).reshape(-1, 4); l = a[:, :3].max(1, keepdims=True); a[:, :3] *= np.minimum(1, 14 / np.maximum(l, 1e-6)); im.pixels[:] = a.ravel(); im.filepath_raw = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/textures/sky.hdr"); im.file_format = "HDR"; im.save()
