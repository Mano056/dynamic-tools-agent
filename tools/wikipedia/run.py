import wikipedia

def run(input):
  try:
    result = wikipedia.summary(input,sentences=3)
    return result
  except:
    return "No result found"
  