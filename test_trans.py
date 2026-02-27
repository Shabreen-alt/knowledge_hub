from deep_translator import GoogleTranslator
import time

translator = GoogleTranslator(source='auto', target='te')
text = "Hello, how are you?"

print(f"Testing translation of: '{text}'...")
try:
    start = time.time()
    result = translator.translate(text)
    end = time.time()
    print(f"Result: {result}")
    print(f"Time: {end - start:.2f}s")
except Exception as e:
    print(f"Error: {e}")
except KeyboardInterrupt:
    print("Caught KeyboardInterrupt!")
