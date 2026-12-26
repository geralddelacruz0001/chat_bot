# groq_chatbot.py
# Terminal na chatbot, gumagamit ng Groq API

import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def chat():
    print("🤖 Groq Chatbot (model: openai/gpt-oss-120b)\n")
    messages = [{"role": "system",
                 "content": "Ikaw ay helpful na assistant. Sumagot sa Tagalog o English."}]
    while True:
        user = input("Ikaw: ").strip()
        if user.lower() == "exit":
            break
        messages.append({"role": "user", "content": user})
        try:
            resp = client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=messages
            )
            reply = resp.choices[0].message.content
            print(f"🤖 AI: {reply}\n")
            messages.append({"role": "assistant", "content": reply})
        except Exception as e:
            print(f"❌ Error: {e}\n")

if __name__ == "__main__":
    chat()