def words:
    {
        "0": "no",
        "1": "one",
        "2": "two",
        "3": "three",
        "4": "four",
        "5": "five",
        "6": "six",
        "7": "seven",
        "8": "eight",
        "9": "nine",
        "10": "ten"
    };

def cap:
    (.[0:1] | ascii_upcase) + .[1:];

def phrase($n):
    "\(words[$n | tostring]) green bottle\(if $n == 1 then "" else "s" end)";

def verse($n):
    (phrase($n) | cap) as $head
    | [
        "\($head) hanging on the wall,",
        "\($head) hanging on the wall,",
        "And if one green bottle should accidentally fall,",
        "There'll be \(phrase($n - 1)) hanging on the wall."
      ];

def song($n; $k):
    if $k <= 0 then []
    elif $k == 1 then verse($n)
    else verse($n) + [""] + song($n - 1; $k - 1)
    end;

song(.startBottles; .takeDown)
