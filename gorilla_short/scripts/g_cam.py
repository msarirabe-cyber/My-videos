"""Position helpers for the camera (Jake + gorilla), shared by g_render.py and the samplers."""
import bpy
from mathutils import Vector as V
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
class Pos:
    def __init__(self, S):
        self.sc = S['sc']; self.arm = S['arm']; self.ga = S['gorilla']
        import g_gorilla as GG
        self.GG = GG; self.FACE_REST = getattr(GG, 'FACE_REST', None)
    def _b(self, arm, name, t):
        self.sc.frame_set(fr(t)); return arm.matrix_world @ arm.pose.bones[name].head
    def jhip(self, t): return self._b(self.arm, 'CC_Base_Hip', t)
    def jhead(self, t): return self._b(self.arm, 'CC_Base_Head', t)
    def jeyes(self, t):
        return (self._b(self.arm, 'CC_Base_L_Eye', t) + self._b(self.arm, 'CC_Base_R_Eye', t)) / 2
    def ghip(self, t): return self._b(self.ga, 'mixamorig:Hips', t)
    def gchest(self, t): return self._b(self.ga, 'mixamorig:Spine2', t)
    def gface(self, t):
        """the gorilla's muzzle (its head is skinned to Spine2): rest muzzle point carried by Spine2"""
        self.sc.frame_set(fr(t)); sp = self.ga.pose.bones['mixamorig:Spine2']; GW = self.ga.matrix_world
        D = (GW @ sp.matrix) @ (GW @ sp.bone.matrix_local).inverted()
        return D @ (V((-0.017, -0.42, 2.33)) * (self.GG.HEIGHT / 2.587))   # same point as stills.py FACE_REST
