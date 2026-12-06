-- Runs the mini shield projectors. The rules are the original Shield Projector's: the
-- shield goes up once the projector is 90% charged, repairs are paid for from its energy,
-- and the shield drops if the energy runs down to 10% or the segment is destroyed.
--
-- Work per tick is kept to the projectors that need it: each projector is looked at once
-- a second, and only those with a damaged shield are looked at every tick.
local shared = require("shared")

local INTERVAL = 60                -- ticks between routine checks of one projector
local PROJECT_ABOVE = 0.9          -- charge at which the shield goes up
local COLLAPSE_AT = 0.1            -- charge at which it drops; repairs never spend below this
local START_CHARGE = 0.1           -- a new projector starts here, so it shows as charging
local ENERGY_PER_HEALTH = 40000    -- joules to repair one point of shield health
local REPAIR_LAG = 10
local FREE_REPAIR = 1              -- health restored per check at no energy cost
local URGENT_BELOW = 500           -- a hit that leaves less health than this is repaired at once
local DESTROYED_BELOW = 0.01       -- fraction of health under which the segment is lost

-- Facing, by eighths of a turn: the step to take, and the suffix of the picture entities.
local FACINGS = {}
local steps = { { 0, -1 }, { 1, -1 }, { 1, 0 }, { 1, 1 }, { 0, 1 }, { -1, 1 }, { -1, 0 }, { -1, -1 } }
for index, name in pairs(shared.directions) do
  local step = steps[index]
  FACINGS[index - 1] = {
    x = step[1], y = step[2], name = name, direction = defines.direction[name],
    picture = (step[1] == 0 or step[2] == 0) and shared.picture_cardinal or shared.picture_diagonal,
  }
end

local function setup_storage()
  storage.minis = storage.minis or {}                  -- unit number -> projector record
  storage.buckets = storage.buckets or {}              -- unit number % INTERVAL -> set of unit numbers
  storage.active = storage.active or {}                -- unit numbers to look at every tick
  storage.barrier_owner = storage.barrier_owner or {}  -- shield segment unit number -> projector unit number
end

local function rebuild_cache()
  storage.buffer = prototypes.entity[shared.name].electric_energy_source_prototype.buffer_capacity
  storage.max_health = {}
  for _, quality in pairs(prototypes.quality) do
    storage.max_health[quality.name] = prototypes.entity[shared.barrier].get_max_health(quality)
  end
end

local function sub_entity_names()
  local names = {}
  for _, direction in pairs(shared.directions) do
    names[#names + 1] = shared.floor_prefix .. direction
    names[#names + 1] = shared.wall_prefix .. direction
  end
  return names
end

------------------------------------------------------------------------------ the shield
-- Takes the shield down. The projector keeps its record and will raise it again.
local function collapse(mini)
  if mini.floor and mini.floor.valid then mini.floor.destroy() end
  if mini.wall and mini.wall.valid then mini.wall.destroy() end
  if mini.barrier and mini.barrier.valid then mini.barrier.destroy() end
  if mini.barrier_unit then storage.barrier_owner[mini.barrier_unit] = nil end
  mini.floor, mini.wall, mini.barrier, mini.barrier_unit = nil, nil, nil, nil
  mini.projecting = false
end

local function project(mini)
  local entity = mini.entity
  local orientation = entity.orientation
  local facing = FACINGS[math.floor(orientation * 8 + 0.5) % 8]
  local surface, force, position = entity.surface, entity.force, entity.position

  local picture_position = { x = position.x + facing.x * facing.picture, y = position.y + facing.y * facing.picture }
  mini.floor = surface.create_entity{ name = shared.floor_prefix .. facing.name, position = picture_position, direction = facing.direction, force = force }
  mini.wall = surface.create_entity{ name = shared.wall_prefix .. facing.name, position = picture_position, direction = facing.direction, force = force }
  if mini.floor then mini.floor.destructible = false end
  if mini.wall then mini.wall.destructible = false end

  -- The segment sits on a circle whose centre is behind the projector, facing outward.
  local angle = math.pi * 2 * orientation
  local barrier = surface.create_entity{
    name = shared.barrier,
    position = {
      x = position.x - facing.x * shared.centre_back + math.sin(angle) * shared.barrier_radius,
      y = position.y - facing.y * shared.centre_back - math.cos(angle) * shared.barrier_radius,
    },
    direction = facing.direction, force = force, quality = entity.quality,
  }
  if not barrier then
    collapse(mini)
    return
  end
  barrier.orientation = orientation
  barrier.minable_flag = false
  barrier.operable = false
  mini.barrier, mini.barrier_unit = barrier, barrier.unit_number
  storage.barrier_owner[barrier.unit_number] = mini.unit_number
  mini.projecting = true
end

-- Spends the projector's energy on repairing its segment. Returns true while the segment
-- is still damaged afterwards.
local function repair(mini, free)
  local barrier, entity = mini.barrier, mini.entity
  local max_health = storage.max_health[mini.quality]
  local health = barrier.health
  if health >= max_health then return false end

  local damage = max_health - health
  local fraction = damage / max_health
  local energy = entity.energy
  local spend = math.min(
    energy - storage.buffer * COLLAPSE_AT,
    damage * ENERGY_PER_HEALTH * fraction * fraction / REPAIR_LAG  -- slows as the segment nears full health
  )
  if spend < 0 then spend = 0 end
  health = health + spend / ENERGY_PER_HEALTH + (free and FREE_REPAIR or 0)
  entity.energy = energy - spend
  if health < max_health * DESTROYED_BELOW then
    barrier.destroy()
    return true  -- the next check finds the segment gone and drops the shield
  end
  if health > max_health then health = max_health end
  barrier.health = health
  return health < max_health
end

---------------------------------------------------------------------- projector records
local function remove(mini)
  collapse(mini)
  local unit = mini.unit_number
  storage.minis[unit] = nil
  storage.active[unit] = nil
  local bucket = storage.buckets[unit % INTERVAL]
  if bucket then bucket[unit] = nil end
end

local function register(entity)
  if not (entity and entity.valid and entity.name == shared.name) then return end
  setup_storage()
  local unit = entity.unit_number
  if storage.minis[unit] then return end
  storage.minis[unit] = { unit_number = unit, entity = entity, quality = entity.quality.name, projecting = false }
  local slot = unit % INTERVAL
  storage.buckets[slot] = storage.buckets[slot] or {}
  storage.buckets[slot][unit] = true
  storage.active[unit] = true  -- look at it on the next tick; a charged copy raises its shield at once
  entity.energy = math.max(entity.energy, storage.buffer * START_CHARGE)
  entity.rotatable = false
  entity.operable = false
end

-- Looks at one projector. Returns true if it should be looked at again next tick.
local function update(mini)
  local entity = mini.entity
  if not entity.valid then
    remove(mini)
    return false
  end
  if mini.disabled then return false end
  local charge = entity.energy / storage.buffer

  if not mini.projecting then
    if charge > PROJECT_ABOVE then project(mini) end
    return false
  end
  if not (mini.barrier and mini.barrier.valid) then
    -- The segment was destroyed: the shield is lost and has to charge up from nothing.
    collapse(mini)
    entity.energy = 0
    return false
  end
  local damaged = repair(mini, true)
  if charge <= COLLAPSE_AT then
    collapse(mini)
    entity.energy = 0
    return false
  end
  return damaged
end

local function on_tick(event)
  local minis, active = storage.minis, storage.active
  if not minis then return end
  for unit in pairs(active) do
    local mini = minis[unit]
    if not (mini and update(mini)) then active[unit] = nil end
  end
  local bucket = storage.buckets[event.tick % INTERVAL]
  if bucket then
    for unit in pairs(bucket) do
      local mini = minis[unit]
      if not mini then
        bucket[unit] = nil
      elseif not active[unit] and update(mini) then
        active[unit] = true
      end
    end
  end
end

--------------------------------------------------------------------------------- events
local function on_built(event)
  register(event.entity)
end

local function on_removed(event)
  local mini = storage.minis and storage.minis[event.entity.unit_number]
  if mini then remove(mini) end
end

-- A hit on a shield segment. The segment is the original mod's entity, so this also fires
-- for the original's shields; those are not in barrier_owner and are left to that mod.
local function on_damaged(event)
  local barrier = event.entity
  if not (barrier and barrier.valid and storage.minis) then return end
  local mini = storage.minis[storage.barrier_owner[barrier.unit_number]]
  if not mini or mini.barrier ~= barrier then return end
  storage.active[mini.unit_number] = true
  if barrier.health < URGENT_BELOW and mini.entity.valid then repair(mini, false) end
end

-- Copies made by Space Exploration when a spaceship moves, or by any other area clone.
-- A copied projector starts afresh; copied shield pieces belong to nothing and are removed.
local function on_cloned(event)
  local copy = event.destination
  if not (copy and copy.valid) then return end
  if copy.name == shared.name then
    register(copy)
  elseif copy.name == shared.barrier then
    local source = event.source
    if source and source.valid and storage.barrier_owner and storage.barrier_owner[source.unit_number] then copy.destroy() end
  else
    copy.destroy()
  end
end

-- The original's toggle key: turns the shield of the selected projector off or back on.
local function on_toggle(event)
  local player = game.get_player(event.player_index)
  local entity = player and player.selected
  if not (entity and entity.valid and entity.name == shared.name and entity.force == player.force) then return end
  local mini = storage.minis and storage.minis[entity.unit_number]
  if not mini then return end
  collapse(mini)
  mini.disabled = not mini.disabled or nil
end

local function on_dolly_moved(event)
  local entity = event.moved_entity
  local mini = entity and entity.unit_number and storage.minis and storage.minis[entity.unit_number]
  if mini then collapse(mini) end
end

local function register_dolly_event()
  if remote.interfaces["PickerDollies"] and remote.interfaces["PickerDollies"]["dolly_moved_entity_id"] then
    script.on_event(remote.call("PickerDollies", "dolly_moved_entity_id"), on_dolly_moved)
  end
end

local function find_on_surface(surface, area)
  for _, entity in pairs(surface.find_entities_filtered{ name = shared.name, area = area }) do register(entity) end
end

local projector_filter = { { filter = "name", name = shared.name } }
for _, name in pairs({ "on_built_entity", "on_robot_built_entity", "script_raised_built", "script_raised_revive", "on_space_platform_built_entity" }) do
  script.on_event(defines.events[name], on_built, projector_filter)
end
for _, name in pairs({ "on_entity_died", "on_robot_mined_entity", "on_player_mined_entity", "script_raised_destroy", "on_space_platform_mined_entity" }) do
  script.on_event(defines.events[name], on_removed, projector_filter)
end
script.on_event(defines.events.on_entity_damaged, on_damaged, { { filter = "name", name = shared.barrier } })

local clone_filter = { { filter = "name", name = shared.name }, { filter = "name", name = shared.barrier } }
for _, name in pairs(sub_entity_names()) do clone_filter[#clone_filter + 1] = { filter = "name", name = name } end
script.on_event(defines.events.on_entity_cloned, on_cloned, clone_filter)

script.on_event(shared.toggle_input, on_toggle)
script.on_event(defines.events.on_tick, on_tick)

script.on_init(function()
  setup_storage()
  rebuild_cache()
  register_dolly_event()
  for _, surface in pairs(game.surfaces) do find_on_surface(surface) end
end)
script.on_load(register_dolly_event)
script.on_configuration_changed(function()
  setup_storage()
  rebuild_cache()
end)

remote.add_interface(shared.name, {
  -- The picture entities this mod creates for a shield. The segment itself is the original mod's.
  get_sub_entity_names = sub_entity_names,
  -- Registers projectors that were placed without a build event.
  find_on_surface = function(data) find_on_surface(data.surface, data.area) end,
})
