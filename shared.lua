-- Names and numbers used by both the prototypes and the runtime script.
local shared = {}

shared.name = "mini-shield-projector"

-- Earendel's Shield Projector, which this is a small version of. Its pictures, its
-- shield segment and its toggle key are used in place; none of its files are copied.
shared.source = "shield-projector"
shared.barrier = "shield-projector-barrier"
shared.source_floor_prefix = "shield-projector-shield-floor-"
shared.source_wall_prefix = "shield-projector-shield-wall-"
shared.toggle_input = "shield-projector-mode-toggle"

shared.floor_prefix = "mini-shield-projector-shield-floor-"
shared.wall_prefix = "mini-shield-projector-shield-wall-"
-- In orientation order: index i faces orientation i / 8.
shared.directions = { "north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest" }

shared.tessaract = "se-naquium-tessaract"
shared.tessaract_technology = "se-naquium-tessaract"

-- The building.
shared.max_health = 500
shared.buffer = "30MJ"
shared.drain = "200kW"
shared.input = "200MW"
shared.technology_count = 500
shared.tessaracts = 1

-- The building's picture is the original at half size (4x4 down to 2x2).
shared.building_scale = 1 / 2
-- The shield's picture is the original at one-third size: the original draws three
-- segments, this draws one.
shared.shield_scale = 1 / 3

-- Geometry, in tiles. The original projector puts its segments on a circle of radius 18
-- whose centre is 5 tiles behind it (4 per axis on diagonals), and its pictures 12 tiles
-- ahead (7.75 per axis). Here the circle is one-third the size and its centre is 2 tiles
-- behind the projector on every facing, so neighbouring projectors can share a centre.
local original = { radius = 18, centre_cardinal = 5, centre_diagonal = 4, picture_cardinal = 12, picture_diagonal = 7.75 }
shared.centre_back = 2
-- The segment sits a little inside the scaled circle (6 tiles) so that eight projectors
-- round a point, or three round a corner, overlap rather than only just touch.
shared.barrier_radius = 5.8
shared.picture_cardinal = (original.picture_cardinal + original.centre_cardinal) * shared.shield_scale - shared.centre_back
shared.picture_diagonal = (original.picture_diagonal + original.centre_diagonal) * shared.shield_scale - shared.centre_back
-- Where the placement preview shows the shield: 4 tiles ahead, a tile deep.
shared.preview_min_range = 3.3
shared.preview_range = 4.3

return shared
