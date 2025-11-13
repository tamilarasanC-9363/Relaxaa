import google.generativeai as genai
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()
api_key = os.getenv('GEMINI_API_KEY')

print("=" * 60)
print("🔍 GEMINI API HEALTH CHECK")
print("=" * 60)
print(f"📅 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

# Check API Key
if not api_key:
    print("❌ ERROR: No API key found in .env file")
    exit(1)

print(f"✅ API Key Found: {api_key[:20]}...{api_key[-4:]}\n")

# Configure Gemini
genai.configure(api_key=api_key)

# Test 1: List Available Models
print("📋 AVAILABLE MODELS:")
print("-" * 60)
try:
    models = []
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            models.append(m.name)
            print(f"  ✓ {m.name}")
    print(f"\n✅ Total models available: {len(models)}\n")
except Exception as e:
    print(f"❌ Error listing models: {e}\n")

# Test 2: Test API with Simple Request
print("🧪 TESTING API RESPONSE:")
print("-" * 60)
test_models = ["gemini-2.0-flash-lite", "gemini-2.0-flash", "gemini-2.5-flash"]

for model_name in test_models:
    try:
        print(f"\nTesting: {model_name}")
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(
            "Say 'Hello' in one word only",
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=10,
                temperature=0.5,
            )
        )
        print(f"  ✅ SUCCESS: {response.text.strip()}")
        print(f"  ⚡ Response received successfully!")
        break
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg:
            print(f"  ⚠️  RATE LIMITED: Too many requests")
        elif "quota" in error_msg.lower():
            print(f"  ❌ QUOTA EXCEEDED: {error_msg[:100]}")
        else:
            print(f"  ❌ ERROR: {error_msg[:100]}")

# Test 3: Check Rate Limits
print("\n" + "=" * 60)
print("📊 API STATUS SUMMARY:")
print("=" * 60)
print("Free Tier Limits:")
print("  • Requests per minute (RPM): 15")
print("  • Requests per day (RPD): 1,500")
print("  • Tokens per minute (TPM): 1 million")
print("\nRecommendations:")
print("  1. Use 'gemini-2.0-flash-lite' for lower resource usage")
print("  2. Add delays between requests (4+ seconds)")
print("  3. Use fallback responses when rate limited")
print("  4. Consider upgrading to paid tier for production use")
print("\n💡 Tip: Wait 60 seconds if you see rate limit errors")
print("=" * 60)
