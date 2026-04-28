import os
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.files.storage import FileSystemStorage
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from xhtml2pdf import pisa
from django.template.loader import get_template
import google.generativeai as genai

from .models import UserRegistrationModel
from users.forms import UserRegistrationForm

# ✅ Gemini API Key
genai.configure(api_key="AIzaSyAuxxCBOgoiBNal0qkg-RIWSITYQJDLKFU")


# ✅ Base Page
def base(request):
    return render(request, 'base.html')


# ✅ User Registration
def UserRegisterActions(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, "Registration successful! Waiting for admin approval.")
            form = UserRegistrationForm()  # clear form

        else:
            # ✅ show real errors
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{error}")

    else:
        form = UserRegistrationForm()

    return render(request, 'UserRegistration.html', {'form': form})

# ✅ User Login
def UserLoginCheck(request):
    if request.method == "POST":
        loginid = request.POST.get('loginid')
        pswd = request.POST.get('password')
        try:
            user = UserRegistrationModel.objects.get(loginid=loginid, password=pswd)
            if user.status == "activated":
                request.session['id'] = user.id
                request.session['loggeduser'] = user.name
                return redirect('UserHome')
            else:
                messages.error(request, 'Your account is not activated.')
        except UserRegistrationModel.DoesNotExist:
            messages.error(request, 'Invalid Login ID or Password')
    return render(request, 'UserLogin.html')


# ✅ User Dashboard
def UserHome(request):
    if 'loggeduser' not in request.session:
        return redirect('UserLoginCheck')

    return render(request, 'users/UserHome.html')


def gemini_recommend(request):
    if 'loggeduser' not in request.session:
        return redirect('UserLoginCheck')

    recommendations = []
    ai_suggestions = []
    explanation = ""
    user_input = None
    category = None

    if request.method == "POST":
        user_input = request.POST.get("query")
        category = request.POST.get("category")

        if user_input and category:
            prompt = f"""
You are a clean AI recommendation system.

Category: {category}
User query: {user_input}

STRICT RULES:
- Do NOT include headings like ### or ---
- Do NOT include introductions
- Only give clean numbered lists

OUTPUT FORMAT:

RECOMMENDATIONS:
1. Item - reason

AI SUGGESTIONS:
1. Item - reason

EXPLANATION:
Short explanation
"""

            try:
                model = genai.GenerativeModel("gemini-2.5-flash")
                response = model.generate_content(prompt)

                text = response.text

                # CLEAN TEXT
                text = text.replace("*", "").replace("#", "").replace("-", "")

                rec_part = ""
                ai_part = ""

                if "AI SUGGESTIONS:" in text:
                    parts = text.split("AI SUGGESTIONS:")
                    rec_part = parts[0].replace("RECOMMENDATIONS:", "").strip()

                    if "EXPLANATION:" in parts[1]:
                        ai_split = parts[1].split("EXPLANATION:")
                        ai_part = ai_split[0].strip()
                        explanation = ai_split[1].strip()

                # FILTER CLEAN ITEMS
                def clean_lines(lines):
                    clean = []
                    for line in lines:
                        line = line.strip()
                        if line and len(line) > 5:
                            clean.append(line)
                    return clean

                recommendations = clean_lines(rec_part.split("\n"))
                ai_suggestions = clean_lines(ai_part.split("\n"))

            except Exception as e:
                explanation = f"Error: {str(e)}"

    return render(request, "users/UserHome.html", {
        "recommendations": recommendations,
        "ai_suggestions": ai_suggestions,
        "explanation": explanation,
        "query": user_input,
        "category": category
    })

    


# ✅ Gemini Utility: Ask Gemini with a prompt
def call_gemini(prompt):
    try:
        model = genai.GenerativeModel("gemini-2.5-flash")    # super fast, newer
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"❌ Gemini Error: {str(e)}"


# ✅ Generative AI Recommender View (based on GANs, VAEs, Hybrid)
def genai_recommender_view(request):
    output = ""
    task = ""
    
    if request.method == 'POST':
        task = request.POST.get("task_type")
        input_text = request.POST.get("input_text", "").strip()

        # Select prompt based on task
        if task == "generate":
            prompt = f"""
Act as a Generative AI system for recommendation. Generate synthetic user-item interaction data using GANs or VAEs.
Context:\n{input_text}
            """
        elif task == "cold_start":
            prompt = f"""
Explain how Generative AI (GANs/VAEs/Hybrids) can solve the cold-start problem in recommender systems.
Scenario:\n{input_text}
            """
        elif task == "diversity":
            prompt = f"""
Suggest how to enhance recommendation diversity using Generative AI (like VAEs or GANs).
Context:\n{input_text}
            """
        elif task == "evaluate":
            prompt = f"""
Analyze the following recommender system design and provide suggestions to improve it using Generative AI (e.g., GANs, VAEs, Transformer models):
\n{input_text}
            """
        else:
            prompt = "Invalid task."

        output = call_gemini(prompt)

    return render(request, 'users/genai_recommender.html', {
        "output": output,
        "task": task
    })


# ✅ Export Gemini Output to PDF
def export_pdf(request):
    if request.method == 'POST':
        html = request.POST.get("pdf_content", "")
        template = get_template("users/pdf.html")
        html_content = template.render({'content': html})
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="genai_output.pdf"'
        pisa_status = pisa.CreatePDF(html_content, dest=response)
        if pisa_status.err:
            return HttpResponse('Error generating PDF', status=500)
        return response


import os
from django.conf import settings
from django.http import FileResponse, Http404

def explore(request):
    file_path = os.path.join(settings.MEDIA_ROOT, 'explore.pdf')

    print("DEBUG PATH:", file_path)  # 👈 add this

    if os.path.exists(file_path):
        return FileResponse(open(file_path, 'rb'), content_type='application/pdf')
    else:
        raise Http404(f"File not found at {file_path}")