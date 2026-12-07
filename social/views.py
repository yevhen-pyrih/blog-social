from django.shortcuts import render
from django.shortcuts import redirect
from django.contrib.auth import login
from .forms import RegisterForm

# Create your views here.
def index(request):
    if request.user.is_authenticated:
        return redirect("my_profile")
    return render(request, "social/index.html")

def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("my_profile")
    else:
        form = RegisterForm()
    return render(request, "social/register.html", {"form": form})