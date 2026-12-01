import sys; sys.path.insert(0, '/home/user/My-videos/skyscraper_short/scripts')
import sets, bpy
from mathutils import Vector
sets.reset(); sets.world(); B = sets.skyscraper(); C, gz = sets.city(); r = sets.site_patch(); print('site', r)
L = sets.LEDGE; print('LEDGE', L)
O = '/home/user/My-videos/skyscraper_short/stills/'
c = sets.camera(loc=(-160, -620, 260), look=(0, 0, 200), lens=30)
sets.render(O + 'city_wide.png', 360, 640, 8)
c.location = L + Vector((-4, -5, 3)); sets.look_at(c, Vector((L.x, -60, 0))); c.data.lens = 18
sets.render(O + 'city_down.png', 360, 640, 8)
c.location = L + Vector((-6, -7, 2.5)); sets.look_at(c, L + Vector((2, 3, -1))); c.data.lens = 24
sets.render(O + 'city_ledge.png', 360, 640, 8)
c.location = Vector((L.x - 6, -29, 1.6)); sets.look_at(c, Vector((L.x + 2, -22, 6))); c.data.lens = 20
sets.render(O + 'city_street.png', 360, 640, 8)
