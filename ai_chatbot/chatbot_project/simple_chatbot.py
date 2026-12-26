# simple_chatbot.py
# Rule-based chatbot, walang kailangang API key, direktang patakbuhin

import random

def chatbot():
    print("🤖 Chatbot: Hello! Type 'exit' para tumigil.")
    responses = {
        "hello": ["Hi there!", "Hello! Kumusta?", "Hey! Ano maitutulong ko?"],
        "kumusta": ["Okay lang ako!", "Mabuti naman, ikaw?"],
        "pangalan": ["Ako si PyBot, ang chatbot mo!"],
        "bye": ["Paalam! Ingat ka!", "Goodbye! Balik ka ha!"],
    }
    while True:
        user = input("Ikaw: ").lower().strip()
        if user == "exit":
            print("🤖 Chatbot: Paalam!")
            break
        matched = False
        for keyword, replies in responses.items():
            if keyword in user:
                print(f"🤖 Chatbot: {random.choice(replies)}")
                matched = True
                break
        if not matched:
            print("🤖 Chatbot: Hindi ko masyadong naintindihan. Pwede mong ulitin?")

if __name__ == "__main__":
    chatbot()