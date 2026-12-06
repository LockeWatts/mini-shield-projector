"""Runs the mod's data-stage and runtime scripts against a small stand-in for Factorio.

This catches Lua errors and logic mistakes, not mistakes about what the real game accepts.
Usage: python3 dev/mock_test.py [mod directory]     (needs `pip install lupa`)
"""
import os, sys
import lupa

MOD = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), ".."))

COMMON = r'''
-- Like Factorio's: a table referenced twice in the original is referenced twice in the copy.
function table.deepcopy(object)
  local lookup = {}
  local function copy(o)
    if type(o) ~= "table" then return o end
    if lookup[o] then return lookup[o] end
    local c = {} lookup[o] = c
    for k, v in pairs(o) do c[copy(k)] = copy(v) end
    return c
  end
  return copy(object)
end
function near(a, b) return math.abs(a - b) < 1e-6 end
function check(condition, message) if not condition then error("CHECK FAILED: " .. message, 2) end end
'''

def runtime():
    L = lupa.LuaRuntime(unpack_returned_tuples=True)
    L.execute('package.path = "%s/?.lua;" .. package.path' % MOD)
    L.execute(COMMON)
    return L

# ------------------------------------------------------------------ data stage
def data_stage():
    L = runtime()
    L.execute(r'''
data = { raw = { ["electric-turret"] = {}, ["simple-entity"] = {}, item = {}, recipe = {}, technology = {} } }
function data:extend(list) for _, p in ipairs(list) do assert(p.type and p.name) data.raw[p.type] = data.raw[p.type] or {}
  assert(not data.raw[p.type][p.name], "duplicate " .. p.name) data.raw[p.type][p.name] = p end end
-- The Shield Projector mod's prototypes, cut down to the fields this mod touches.
local main = { layers = { { filename = "projector.png", width = 196, height = 284, shift = { 1 / 32, -24 / 32 }, scale = 0.575 },
                          { filename = "shadow.png", draw_as_shadow = true, shift = { 1 + 22 / 32, -8 / 32 }, scale = 0.575 } } }
local blank = { filename = "blank.png", width = 1, height = 1 }
data.raw["electric-turret"]["shield-projector"] = { type = "electric-turret", name = "shield-projector", icon = "projector-icon.png", icon_size = 64,
  minable = { mining_time = 0.5, result = "shield-projector" }, max_health = 1000, flags = { "placeable-player", "player-creation", "building-direction-8-way" },
  collision_box = { { -1.7, -1.7 }, { 1.7, 1.7 } }, selection_box = { { -2, -2 }, { 2, 2 } },
  energy_source = { type = "electric", buffer_capacity = "100MJ", drain = "1MW", input_flow_limit = "200MW", usage_priority = "primary-input" },
  attack_parameters = { type = "projectile", min_range = 9.5 * 4 / 3, range = 10.5 * 4 / 3, turn_range = 0.19, source_offset = { 0, -0.85587225 } },
  folded_animation = main, prepared_animation = main, folding_animation = blank, preparing_animation = blank,
  graphics_set = { base_visualisation = { animation = blank } },
  water_reflection = { pictures = { filename = "reflection.png", scale = 5, shift = { 0, 1.25 } } } }
for _, direction in pairs({ "north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest" }) do
  for _, kind in pairs({ "floor", "wall" }) do
    local name = "shield-projector-shield-" .. kind .. "-" .. direction
    data.raw["simple-entity"][name] = { type = "simple-entity", name = name, hidden = true, drawing_box_vertical_extension = 6,
      animations = { filename = kind .. "-" .. direction .. ".png", scale = 0.5 * 4 / 3, shift = { 0.9, -1.2 }, frame_count = 24 } }
  end
end
data.raw.item["shield-projector"] = { type = "item", name = "shield-projector", icon = "projector-icon.png", icon_size = 64, order = "z", stack_size = 50, place_result = "shield-projector" }
data.raw.item["se-naquium-tessaract"] = { type = "item", name = "se-naquium-tessaract", icon = "tessaract.png", icon_size = 64 }
local function I(name, amount) return { type = "item", name = name, amount = amount } end
data.raw.recipe["shield-projector"] = { type = "recipe", name = "shield-projector", enabled = false, energy_required = 16,
  ingredients = { I("se-dynamic-emitter", 16), I("se-holmium-cable", 160), I("se-heavy-composite", 16), I("battery", 160), I("se-quantum-processor", 32) },
  results = { I("shield-projector", 1) } }
data.raw.technology["shield-projector"] = { type = "technology", name = "shield-projector", icon = "projector-tech.png", icon_size = 128, order = "e-g",
  unit = { count = 200, time = 60, ingredients = { { "se-energy-science-pack-4", 1 }, { "se-material-science-pack-3", 1 } } } }
data.raw.technology["se-naquium-tessaract"] = { type = "technology", name = "se-naquium-tessaract", order = "e-g",
  unit = { count = 500, time = 60, ingredients = { { "se-astronomic-science-pack-4", 1 }, { "se-energy-science-pack-4", 1 }, { "se-material-science-pack-4", 1 }, { "se-deep-space-science-pack-2", 1 } } } }
''')
    L.execute('dofile("%s/data.lua")' % MOD)
    # Another mod changes the original after our data stage, as Krastorio 2 does.
    L.execute(r'''
for _, ingredient in pairs(data.raw.recipe["shield-projector"].ingredients) do if ingredient.name == "battery" then ingredient.name = "kr-lithium-sulfur-battery" end end
table.insert(data.raw.technology["se-naquium-tessaract"].unit.ingredients, { "kr-advanced-tech-card", 1 })
''')
    L.execute('dofile("%s/data-final-fixes.lua")' % MOD)
    print(L.eval(r'''(function()
  local out = {}
  local p = data.raw["electric-turret"]["mini-shield-projector"]
  check(p.max_health == 500 and p.energy_source.buffer_capacity == "30MJ" and p.energy_source.drain == "200kW" and p.energy_source.input_flow_limit == "200MW", "building stats")
  check(p.minable.result == "mini-shield-projector" and p.collision_box[2][1] == 0.85 and p.selection_box[2][1] == 1, "building size")
  local layer = p.folded_animation.layers[1]
  check(near(layer.scale, 0.2875), "building picture is scaled once, got " .. layer.scale)
  check(p.prepared_animation.layers[1] == layer, "shared animation stays shared")
  check(near(layer.shift[2], -12 / 32) and near(p.water_reflection.pictures.scale, 2.5), "building shifts")
  check(near(data.raw["electric-turret"]["shield-projector"].folded_animation.layers[1].scale, 0.575), "original building untouched")
  out[#out + 1] = "BUILDING health " .. p.max_health .. ", buffer " .. p.energy_source.buffer_capacity .. ", drain " .. p.energy_source.drain .. ", input " .. p.energy_source.input_flow_limit .. ", picture scale " .. layer.scale .. ", icon layers " .. #p.icons
  local count = 0
  for name, e in pairs(data.raw["simple-entity"]) do
    if name:find("^mini%-") then
      count = count + 1
      check(near(e.animations.scale, 2 / 9) and near(e.animations.shift[1], 0.3) and near(e.drawing_box_vertical_extension, 2), "shield picture scale for " .. name)
      check(e.animations.filename == data.raw["simple-entity"][name:sub(6)].animations.filename, "shield picture file for " .. name)
    else check(near(e.animations.scale, 2 / 3), "original shield picture untouched") end
  end
  check(count == 16, "16 shield picture entities, got " .. count)
  out[#out + 1] = "SHIELD PICTURES " .. count .. " at scale " .. data.raw["simple-entity"]["mini-shield-projector-shield-wall-north"].animations.scale
  local r = data.raw.recipe["mini-shield-projector"]
  local parts, tessaracts = {}, 0
  for _, ing in ipairs(r.ingredients) do parts[#parts + 1] = ing.amount .. " " .. ing.name if ing.name == "se-naquium-tessaract" then tessaracts = ing.amount end end
  check(#r.ingredients == 6 and tessaracts == 1 and r.results[1].name == "mini-shield-projector" and r.enabled == false and r.energy_required == 16, "recipe")
  check(#data.raw.recipe["shield-projector"].ingredients == 5, "original recipe untouched")
  out[#out + 1] = "RECIPE " .. table.concat(parts, ", ")
  local t = data.raw.technology["mini-shield-projector"]
  local packs = {} for _, pack in ipairs(t.unit.ingredients) do packs[#packs + 1] = pack[1] end
  check(#packs == 5 and t.unit.count == 500 and t.effects[1].recipe == "mini-shield-projector" and t.prerequisites[1] == "shield-projector" and t.prerequisites[2] == "se-naquium-tessaract", "technology")
  out[#out + 1] = "TECHNOLOGY " .. t.unit.count .. " x " .. table.concat(packs, ", ")
  check(data.raw.item["mini-shield-projector"].place_result == "mini-shield-projector" and #data.raw.item["mini-shield-projector"].icons == 2, "item")
  return table.concat(out, "\n")
end)()'''))

# -------------------------------------------------------------------- runtime
def control_stage():
    L = runtime()
    L.execute(r'''
defines = { events = {}, direction = { north = 0, northeast = 2, east = 4, southeast = 6, south = 8, southwest = 10, west = 12, northwest = 14 } }
for i, name in ipairs({ "on_built_entity", "on_robot_built_entity", "script_raised_built", "script_raised_revive", "on_space_platform_built_entity", "on_entity_died",
  "on_robot_mined_entity", "on_player_mined_entity", "script_raised_destroy", "on_space_platform_mined_entity", "on_entity_damaged", "on_entity_cloned", "on_tick" }) do defines.events[name] = i end
handlers, storage = {}, {}
script = { on_event = function(id, handler) assert(id ~= nil, "unknown event") handlers[id] = handler end, on_init = function(f) handlers.init = f end,
  on_load = function(f) handlers.load = f end, on_configuration_changed = function(f) handlers.changed = f end }
remote = { interfaces = {}, add_interface = function(name, functions) remote.interfaces[name] = functions end }
local normal = { name = "normal" }
prototypes = { quality = { normal = normal }, entity = {
  ["mini-shield-projector"] = { electric_energy_source_prototype = { buffer_capacity = 30e6 } },
  ["shield-projector-barrier"] = { get_max_health = function() return 5000 end } } }
local next_unit, created = 100, {}
surface = { name = "nauvis" }
local function entity(fields)
  next_unit = next_unit + 1
  fields.unit_number, fields.valid, fields.surface, fields.force, fields.quality = next_unit, true, surface, "player", normal
  fields.destroy = function() fields.valid = false end
  return fields
end
function surface.create_entity(spec)
  local e = entity({ name = spec.name, position = spec.position, direction = spec.direction, health = 5000 })
  created[#created + 1] = e
  return e
end
function surface.find_entities_filtered() return {} end
game = { surfaces = { surface }, get_player = function() return player end }
function new_projector(x, y, orientation, energy) return entity({ name = "mini-shield-projector", position = { x = x, y = y }, orientation = orientation, energy = energy or 0 }) end
function fire(name, event) handlers[defines.events[name]](event) end
tick = 0
-- One tick: the grid tops projectors up, the drain takes its share, then the script runs.
function run(ticks, projectors, power)
  for _ = 1, ticks do
    tick = tick + 1
    for _, p in pairs(projectors) do if p.valid then p.energy = math.max(0, math.min(30e6, p.energy + ((power or 200e6) - 200e3) / 60)) end end
    fire("on_tick", { tick = tick })
  end
end
function live(name) local found = {} for _, e in ipairs(created) do if e.valid and e.name:sub(-#name) == name then found[#found + 1] = e end end return found end
''')
    L.execute('dofile("%s/control.lua")' % MOD)
    print(L.eval(r'''(function()
  local out = {}
  handlers.init() handlers.load()
  check(remote.interfaces["mini-shield-projector"].get_sub_entity_names()[16] ~= nil, "remote interface")

  -- Building and charging. A new projector starts at 10% and has no shield until 90%.
  local north = new_projector(10, 20, 0)
  fire("on_built_entity", { entity = north })
  check(near(north.energy, 3e6) and north.rotatable == false, "new projector starts at 10% charge")
  run(1, { north }, 0)
  check(#live("barrier") == 0, "no shield at 10% charge")
  run(120, { north })
  local barrier = live("barrier")[1]
  check(barrier and #live("floor-north") == 1 and #live("wall-north") == 1, "shield up once charged")
  check(near(barrier.position.x, 10) and near(barrier.position.y, 20 + 2 - 5.8) and barrier.orientation == 0, "segment 3.8 tiles ahead when facing north")
  local picture = live("wall-north")[1]
  check(near(picture.position.y, 20 - (17 / 3 - 2)) and picture.destructible == false, "picture position when facing north")
  out[#out + 1] = string.format("NORTH   segment at (%.2f, %.2f), picture at (%.2f, %.2f)", barrier.position.x - 10, barrier.position.y - 20, picture.position.x - 10, picture.position.y - 20)

  local diagonal = new_projector(0, 0, 0.125, 30e6)
  fire("on_robot_built_entity", { entity = diagonal })
  run(1, { north, diagonal })
  local d_barrier, d_picture = live("barrier")[2], live("floor-northeast")[1]
  check(d_barrier and near(d_barrier.position.x, -2 + 5.8 * math.sin(math.pi / 4)) and near(d_barrier.position.y, 2 - 5.8 * math.cos(math.pi / 4)), "segment position when facing northeast")
  check(d_barrier.orientation == 0.125 and d_barrier.direction == 2 and near(d_picture.position.x, 11.75 / 3 - 2) and near(d_picture.position.y, -(11.75 / 3 - 2)), "picture position when facing northeast")
  out[#out + 1] = string.format("NORTHEAST segment at (%.2f, %.2f), picture at (%.2f, %.2f)", d_barrier.position.x, d_barrier.position.y, d_picture.position.x, d_picture.position.y)

  -- Three projectors round a corner share a centre: north (-2, 0), northeast (0, 0), east (0, 2).
  local corner = { new_projector(-2, 0, 0, 30e6), new_projector(0, 2, 0.25, 30e6) }
  for _, p in pairs(corner) do fire("on_built_entity", { entity = p }) end
  run(1, corner)
  local all = live("barrier")
  local n, e = all[3].position, all[4].position
  check(near(n.x, -2) and near(n.y, 2 - 5.8) and near(e.x, -2 + 5.8) and near(e.y, 2), "corner segments sit on one circle")
  local function gap(a, a_dir, b, b_dir) -- distance between the facing ends of two segments
    local ax, ay = a.x + 2.4667 * a_dir[1], a.y + 2.4667 * a_dir[2]
    local bx, by = b.x - 2.4667 * b_dir[1], b.y - 2.4667 * b_dir[2]
    return math.sqrt((ax - bx) ^ 2 + (ay - by) ^ 2)
  end
  local s = math.sqrt(0.5)
  local joint = gap(n, { 1, 0 }, d_barrier.position, { s, s })
  check(joint < 0.5, "corner joint closes within the segment's half thickness, got " .. joint)
  out[#out + 1] = string.format("CORNER  segment ends are %.2f tiles apart (segments are 1 tile thick)", joint)
  for _, p in pairs(corner) do fire("on_entity_died", { entity = p }) end
  check(#live("barrier") == 2, "destroyed projectors take their shields with them")

  -- Damage: repairs come out of the projector's energy and never take it under 10%.
  north.energy = 30e6
  barrier.health = 3000
  fire("on_entity_damaged", { entity = barrier })
  run(1, { north }, 0)
  local repaired, spent = barrier.health - 3000, 30e6 - 200e3 / 60 - north.energy
  check(near(repaired, 33) and near(spent, (repaired - 1) * 40000), "repair costs 40 kJ a point, plus one free point")
  out[#out + 1] = string.format("REPAIR  %.0f health in one tick for %.2f MJ", repaired, spent / 1e6)
  barrier.health, north.energy = 600, 5e6
  run(1, { north }, 0)
  check(near(north.energy, 3e6) and barrier.valid and barrier.health > 640, "with little energy left, repairs take it down to 10% charge and no further")
  run(1800, { north })  -- the last fifth of the health comes back slowly
  check(barrier.health == 5000 and next(storage.active) == nil, "full repair with power, then back to one check a second")

  -- A hit that leaves the segment nearly dead is repaired on the spot.
  barrier.health = 100
  fire("on_entity_damaged", { entity = barrier })
  check(barrier.health > 100, "urgent repair inside the damage event")
  run(1800, { north })

  -- The original mod's own shield segments are ignored.
  local foreign = surface.create_entity({ name = "shield-projector-barrier", position = { x = 50, y = 50 } })
  foreign.health = 10
  fire("on_entity_damaged", { entity = foreign })
  check(foreign.health == 10 and next(storage.active) == nil, "other shields are left alone")
  foreign.destroy()

  -- Losing the segment drops the shield and empties the projector; it comes back when recharged.
  barrier.destroy()
  fire("on_entity_damaged", { entity = barrier })
  run(60, { north }, 0)
  check(north.energy == 0 and #live("wall-north") == 0, "shield lost with its segment")
  run(120, { north })
  check(#live("wall-north") == 1 and storage.minis[north.unit_number].barrier.health == 5000, "shield returns at full health")
  barrier = storage.minis[north.unit_number].barrier

  -- Running out of power drops the shield too.
  north.energy = 2e6
  run(60, { north }, 0)
  check(not barrier.valid and north.energy == 0, "shield drops at 10% charge")
  run(120, { north })
  barrier = storage.minis[north.unit_number].barrier

  -- The toggle key turns the selected projector's shield off, then back on.
  player = { selected = north, force = "player" }
  handlers["shield-projector-mode-toggle"]({ player_index = 1 })
  run(120, { north })
  check(not barrier.valid and #live("wall-north") == 0, "toggled off")
  handlers["shield-projector-mode-toggle"]({ player_index = 1 })
  run(60, { north })
  check(#live("wall-north") == 1, "toggled back on")
  barrier = storage.minis[north.unit_number].barrier

  -- A spaceship move, as Space Exploration does it: segments destroyed, the ship cloned
  -- (pictures standing on it included), then the old entities destroyed with an event.
  local floor, wall = live("floor-north")[1], live("wall-north")[1]
  barrier.destroy()
  local copy = new_projector(10, 20, 0, north.energy)
  local floor_copy = surface.create_entity({ name = floor.name, position = floor.position })
  fire("on_entity_cloned", { source = north, destination = copy })
  fire("on_entity_cloned", { source = floor, destination = floor_copy })
  check(not floor_copy.valid, "copied shield picture removed")
  north.destroy()
  fire("script_raised_destroy", { entity = north })
  check(not floor.valid and not wall.valid and storage.minis[north.unit_number] == nil, "old projector cleaned up")
  run(1, { copy })
  check(#live("wall-north") == 1 and storage.minis[copy.unit_number].projecting, "copied projector raises its shield on the next tick")

  -- A projector that vanishes without an event (its surface was deleted) is forgotten.
  diagonal.valid = false
  run(60, { copy })
  check(storage.minis[diagonal.unit_number] == nil, "vanished projector forgotten")

  -- Mining removes the projector and its shield.
  fire("on_player_mined_entity", { entity = copy })
  check(#live("wall-north") == 0 and storage.minis[copy.unit_number] == nil, "mined projector cleaned up")
  check(next(storage.minis) == nil and next(storage.barrier_owner) == nil and next(storage.active) == nil, "nothing left behind")
  local leftovers = 0 for _, bucket in pairs(storage.buckets) do for _ in pairs(bucket) do leftovers = leftovers + 1 end end
  check(leftovers == 0, "check schedule emptied")
  handlers.changed()
  out[#out + 1] = "RUNTIME build, charge, project, repair, collapse, toggle, ship move and removal all behave"
  return table.concat(out, "\n")
end)()'''))

data_stage()
control_stage()
print("OK")
