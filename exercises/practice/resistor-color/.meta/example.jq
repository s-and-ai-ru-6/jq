# Invariant: Resistor band colors correspond directly to their 0-indexed position in the standard encoding sequence.
[
    "black",
    "brown",
    "red",
    "orange",
    "yellow",
    "green",
    "blue",
    "violet",
    "grey",
    "white"
] as $colors |

.input.color as $target_color |

if .property == "colorCode" then
    ($colors | index($target_color))
elif .property == "colors" then
    $colors
else
    empty
end
