from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import requests
import json
import logging

logger = logging.getLogger(__name__)

# ==================== OLLAMA CONFIG ====================
OLLAMA_API_URL = "http://127.0.0.1:11434/api/generate"
OLLAMA_MODEL = "tinyllama"

# ==================== SYSTEM PROMPT ====================
SYSTEM_PROMPT = (
    "You are Neuro. "
    "Reply once. "
    "No roleplay. "
    "No system text. "
    "Keep response short and helpful."
)

# ==================== HOME ====================
def home(request):
    return redirect("login")


# ==================== SIGNUP ====================
def signup_view(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "").strip()

        if not email or not password:
            return render(request, "signup.html", {"error": "Fill all fields"})

        if User.objects.filter(username=email).exists():
            return render(request, "signup.html", {"error": "Email already exists"})

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password
        )
        login(request, user)
        return redirect("chat")

    return render(request, "signup.html")


# ==================== LOGIN ====================
def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "").strip()

        user = authenticate(request, username=email, password=password)
        if user:
            login(request, user)
            return redirect("chat")

        return render(request, "login.html", {"error": "Invalid credentials"})

    return render(request, "login.html")


# ==================== LOGOUT ====================
def logout_view(request):
    logout(request)
    return redirect("login")


# ==================== CHAT PAGE ====================
@login_required(login_url="login")
def chat_page(request):
    return render(request, "chat.html", {
        "username": request.user.email.split("@")[0].title()
    })


# ==================== CHAT API ====================
@csrf_exempt
@require_http_methods(["POST"])
@login_required(login_url="login")
def chat_api(request):

    try:
        data = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"reply": "Neuro: Invalid request."}, status=400)

    user_message = data.get("message", "").strip()
    if not user_message:
        return JsonResponse({"reply": "Neuro: Please enter a message."}, status=400)

    user_message = user_message[:1000]

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": f"{SYSTEM_PROMPT}\n\nUser: {user_message}\n\nNeuro:",
        "stream": False,
        "options": {
            "temperature": 0.6,
            "num_predict": 100,
            "num_ctx": 512,
            "top_k": 40,
            "top_p": 0.9,
            "repeat_penalty": 1.1,
        }
    }

    try:
        response = requests.post(
            OLLAMA_API_URL,
            json=payload,
            timeout=30,
            headers={"Content-Type": "application/json"}
        )
        response.raise_for_status()

        reply = response.json().get("response", "").strip()

        # ==================== CLEAN RESPONSE ====================
        # Remove system prompt leakage
        if "User:" in reply:
            reply = reply.split("User:")[0].strip()
        
        if "System:" in reply:
            reply = reply.split("System:")[0].strip()

        # Remove everything after "User:"
        lines = reply.split("\n")
        reply = lines[0].strip()

        # Ensure response exists
        if not reply:
            reply = "Neuro: I'm thinking about that."

        # Add prefix if missing
        if not reply.startswith("Neuro:"):
            reply = "Neuro: " + reply

        return JsonResponse({"reply": reply}, status=200)

    except requests.exceptions.Timeout:
        return JsonResponse({"reply": "Neuro: Taking too long. Try again."}, status=510)

    except requests.exceptions.ConnectionError:
        return JsonResponse(
            {"reply": "Neuro: Cannot connect to Ollama. Is it running?"},
            status=503
        )

    except Exception as e:
        logger.error(f"Chat API error: {str(e)}")
        return JsonResponse(
            {"reply": "Neuro: Something went wrong."},
            status=500
        )