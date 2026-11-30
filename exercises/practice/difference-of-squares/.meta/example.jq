# For n, seq materializes n values. The sum and map each visit those values
# once, so this reference does O(n) jq work and O(n) auxiliary space.
def seq: [range(1; . + 1)];
def square: . * .;
def squareOfSum: seq | add | square ;
def sumOfSquares: seq | map(square) | add ;

.property as $fn
| .input.number
| if   $fn == "squareOfSum" then squareOfSum
  elif $fn == "sumOfSquares" then sumOfSquares
  else (squareOfSum - sumOfSquares)
  end
