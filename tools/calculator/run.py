def run(input):
  allowed_chars = "0123456789+-*/.() "
  for char in input:
    if char not in allowed_chars:
      return "Invalid input"
  if "=" in input:
    input = input.split("=")[0].strip()
  return str(eval(input))
  