def makeMap($shift):
  "abcdefghijklmnopqrstuvwxyz" as $alphabet
  # Rotate the alphabet once, then pair each source letter with its destination.
  | ($alphabet[$shift:26] + $alphabet[0:$shift]) as $shifted_alphabet
  | reduce range(26) as $index ({};
      $alphabet[$index:$index + 1] as $source_letter
      | $shifted_alphabet[$index:$index + 1] as $target_letter
      | . + {($source_letter): $target_letter}
          + {($source_letter | ascii_upcase): ($target_letter | ascii_upcase)}
    )
;

def rotate:
  if .text == ""
  then .rotated
  else
    .text[0:1] as $char
    | .text |= .[1:length]
    | .rotated += (.rotation[$char] // $char)
    | rotate
  end
;

{"text": .text, "rotated": "", "rotation": makeMap(.shiftKey)} | rotate
