def fail($msg): $msg | halt_error;

.phrase
| gsub("[() +.-]"; "")
| if length < 10 then fail("must not be fewer than 10 digits")
  elif length > 11 then fail("must not be greater than 11 digits")
  elif length == 11 and (startswith("1") | not) then fail("11 digits must start with 1")
  else (if length == 11 then .[1:] else . end)
  end
| if test("[[:alpha:]]") then fail("letters not permitted")
  elif test("[^[:digit:]]") then fail("punctuations not permitted")
  elif .[0:1] == "0" then fail("area code cannot start with zero")
  elif .[0:1] == "1" then fail("area code cannot start with one")
  elif .[3:4] == "0" then fail("exchange code cannot start with zero")
  elif .[3:4] == "1" then fail("exchange code cannot start with one")
  else .
  end
