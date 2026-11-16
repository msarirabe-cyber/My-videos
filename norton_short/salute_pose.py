SALUTE = dict(f=0.17, l=0.11, z=0.11)          # 10 mm clear of the cap and head (searched)
def salute(a, yaw, cfg=None):
    """Right-hand salute: fingertips at the right brow just in front of the cap peak, palm down; the hand
    is kept clear of the head and cap (offsets found by an intersection search)."""
    c = cfg or SALUTE
    F_, L_ = kit.fwd(yaw), kit.left(yaw)
    head = a.P('head')
    tip_target = head + F_ * c['f'] - L_ * c['l'] + Vector((0, 0, c['z']))
    wrist = tip_target - L_ * 0.12 - Vector((0, 0, 0.035))
    a.arm_ik('R', wrist, -L_ * 1.0 + F_ * 0.35 + Vector((0, 0, -0.1)))
    a.hand('R', (L_ * 1.0 + F_ * 0.1 + Vector((0, 0, 0.25))).normalized(), -F_ * 0.5 + Vector((0, 0, -0.85)))
    a.curl('R', 0.05, thumb=0.1)
