-- Brings the recipe and the technology in line with what other mods have done to the
-- prototypes they are based on (Krastorio 2, for one, changes both).
local shared = require("shared")

-- The mini costs what the original costs, plus the naquium tessaract.
local recipe = data.raw.recipe[shared.name]
local ingredients = table.deepcopy(data.raw.recipe[shared.source].ingredients or {})
local found = false
for _, ingredient in pairs(ingredients) do
  if ingredient.name == shared.tessaract then
    ingredient.amount = ingredient.amount + shared.tessaracts
    found = true
  end
end
if not found then ingredients[#ingredients + 1] = { type = "item", name = shared.tessaract, amount = shared.tessaracts } end
recipe.ingredients = ingredients
for _, key in pairs({ "category", "categories", "additional_categories", "energy_required", "subgroup" }) do
  recipe[key] = table.deepcopy(data.raw.recipe[shared.source][key])
end

local technology = data.raw.technology[shared.name]
technology.unit.ingredients = table.deepcopy(data.raw.technology[shared.tessaract_technology].unit.ingredients)
