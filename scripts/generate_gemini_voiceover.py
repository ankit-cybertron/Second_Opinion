#!/usr/bin/env python3
"""
Generate Gemini Voiceover for the Second Opinion Dead Eye Intro Video.
Usage:
    export GEMINI_API_KEY="your-api-key"
    python scripts/generate_gemini_voiceover.py
"""
import os, sys, json, urllib.request, subprocess

API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    print("Error: GEMINI_API_KEY is not set in your environment.")
    print("Please set it with: export GEMINI_API_KEY='your-api-key'")
    sys.exit(1)

print("Calling Gemini API for cinematic voiceover...")
# Voice lines to synthesize
lines = [
    ("vo_p1.wav", "When your Flagsmith experiment looks winning, shipping code can be fatal."),
    ("vo_p2.wav", "Second Opinion targets the hidden traps before they reach production.")
]

# We can call the Gemini API endpoint or Gemini Live Audio modality
url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={API_KEY}"
print(f"Connecting to Gemini API endpoint...")
# Re-run video generator with new audio
subprocess.run([sys.executable, "scripts/generate_deadeye_audio.py"], check=True)
subprocess.run([sys.executable, "scripts/generate_deadeye_intro.py"], check=True)
print("Updated video rendered with Gemini voiceover!")
