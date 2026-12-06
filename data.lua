-- Mini shield projector: a half-size copy of Earendel's shield projector that projects one
-- shield segment close to itself. Everything is derived from the original's prototypes at
-- load time, so its pictures are used in place and changes other mods make to it carry over.
local shared = require("shared")

local source = data.raw["electric-turret"][shared.source]
assert(source, "Mini Shield Projector needs the Shield Projector mod's '" .. shared.source .. "' entity")

-- Multiplies the scale and shift of every picture inside a prototype. Tables can be
-- referenced from more than one place, so each is only scaled once.
local function scale_pictures(value, factor, seen)
  if type(value) ~= "table" or seen[value] then return end
  seen[value] = true
  if value.filename then
    value.scale = (value.scale or 1) * factor
    if value.shift then value.shift = { value.shift[1] * factor, value.shift[2] * factor } end
  end
  for _, child in pairs(value) do scale_pictures(child, factor, seen) end
end

-- Item and entity icon: the original's, with the naquium tessaract in the corner.
local function icons(prototype, corner_scale, corner_shift)
  local layers = prototype.icons and table.deepcopy(prototype.icons) or { { icon = prototype.icon, icon_size = prototype.icon_size } }
  local tessaract = data.raw.item[shared.tessaract]
  if tessaract and tessaract.icon then
    layers[#layers + 1] = { icon = tessaract.icon, icon_size = tessaract.icon_size or 64, scale = corner_scale, shift = { corner_shift, corner_shift } }
  end
  return layers
end

----------------------------------------------------------------------------- the building
local projector = table.deepcopy(source)
projector.name = shared.name
projector.icons = icons(source, 0.25, 8)
projector.icon, projector.icon_size = nil, nil
projector.minable.result = shared.name
projector.max_health = shared.max_health
projector.collision_box = { { -0.85, -0.85 }, { 0.85, 0.85 } }
projector.selection_box = { { -1, -1 }, { 1, 1 } }
projector.energy_source.buffer_capacity = shared.buffer
projector.energy_source.drain = shared.drain
projector.energy_source.input_flow_limit = shared.input
projector.attack_parameters.min_range = shared.preview_min_range
projector.attack_parameters.range = shared.preview_range
if projector.attack_parameters.source_offset then
  local offset = projector.attack_parameters.source_offset
  projector.attack_parameters.source_offset = { offset[1] * shared.building_scale, offset[2] * shared.building_scale }
end
scale_pictures(projector, shared.building_scale, {})

------------------------------------------------------------------------ the shield pictures
local effects = {}
for _, direction in pairs(shared.directions) do
  for source_prefix, prefix in pairs({ [shared.source_floor_prefix] = shared.floor_prefix, [shared.source_wall_prefix] = shared.wall_prefix }) do
    local original = data.raw["simple-entity"][source_prefix .. direction]
    assert(original, "Mini Shield Projector could not find the Shield Projector mod's '" .. source_prefix .. direction .. "'")
    local effect = table.deepcopy(original)
    effect.name = prefix .. direction
    effect.localised_name = { "entity-name.mini-shield-projector-shield" }
    if effect.drawing_box_vertical_extension then
      effect.drawing_box_vertical_extension = effect.drawing_box_vertical_extension * shared.shield_scale
    end
    scale_pictures(effect, shared.shield_scale, {})
    effects[#effects + 1] = effect
  end
end

------------------------------------------------------------------- item, recipe, technology
local item = table.deepcopy(data.raw.item[shared.source])
item.name = shared.name
item.icons = icons(data.raw.item[shared.source], 0.25, 8)
item.icon, item.icon_size = nil, nil
item.place_result = shared.name
item.order = (item.order or "z") .. "-b[mini]"

local recipe = table.deepcopy(data.raw.recipe[shared.source])
recipe.name = shared.name
recipe.results = { { type = "item", name = shared.name, amount = 1 } }
recipe.main_product = nil
recipe.enabled = false
-- The ingredients are set in data-final-fixes, once every mod has had its say on the original's.

local source_technology = data.raw.technology[shared.source]
local tessaract_technology = data.raw.technology[shared.tessaract_technology]
assert(tessaract_technology, "Mini Shield Projector needs Space Exploration's '" .. shared.tessaract_technology .. "' technology")
local technology = {
  type = "technology",
  name = shared.name,
  icons = icons(source_technology, 1, 32),
  order = source_technology.order,
  prerequisites = { shared.source, shared.tessaract_technology },
  effects = { { type = "unlock-recipe", recipe = shared.name } },
  -- Needs what the naquium tessaract needs: energy 4, material 4, astronomic 4, deep space 2.
  unit = { count = shared.technology_count, time = 60, ingredients = table.deepcopy(tessaract_technology.unit.ingredients) },
}

data:extend({ projector, item, recipe, technology })
data:extend(effects)
