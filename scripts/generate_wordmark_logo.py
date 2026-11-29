import subprocess
from PIL import Image

# Design a clean, modern, minimalist wordmark logo for Second Opinion
# Vector SVG: width=600, height=120, transparent background
svg_content = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 130" width="680" height="130" fill="none">
  <defs>
    <linearGradient id="shieldGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="100%" stop-color="#2563eb"/>
    </linearGradient>
    <linearGradient id="glowGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.3"/>
      <stop offset="100%" stop-color="#2563eb" stop-opacity="0"/>
    </linearGradient>
    <filter id="softGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="6" result="blur"/>
      <feComposite in="SourceGraphic" in2="blur" operator="over"/>
    </filter>
  </defs>

  <!-- Left Shield Icon Mark -->
  <g transform="translate(25, 20)">
    <!-- Subtle glow background -->
    <path d="M 45 5 L 82 18 C 82 58, 62 82, 45 92 C 28 82, 8 58, 8 18 Z" fill="url(#glowGrad)" filter="url(#softGlow)"/>
    <!-- Outer Shield Contour -->
    <path d="M 45 8 L 80 20 C 80 56, 61 78, 45 88 C 29 78, 10 56, 10 20 Z" fill="#0f172a" stroke="url(#shieldGrad)" stroke-width="4.5" stroke-linejoin="round"/>
    <!-- Inner Checkmark / Gate Motif -->
    <path d="M 28 48 L 40 60 L 62 36" fill="none" stroke="#38bdf8" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
  </g>

  <!-- Typography: SECOND OPINION -->
  <!-- "SECOND" in bold modern sans-serif -->
  <text x="135" y="72" font-family="-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif" font-size="52" font-weight="800" fill="#ffffff" letter-spacing="2">SECOND</text>
  
  <!-- "OPINION" in high-contrast cyan / slate accent -->
  <text x="375" y="72" font-family="-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif" font-size="52" font-weight="300" fill="#38bdf8" letter-spacing="4">OPINION</text>

  <!-- Subtitle pill tagline -->
  <text x="138" y="98" font-family="-apple-system, BlinkMacSystemFont, 'Menlo', monospace" font-size="13" font-weight="600" fill="#94a3b8" letter-spacing="4">AUTOMATED EXPERIMENTATION GATEWAY</text>
  <circle cx="490" cy="94" r="3" fill="#10b981"/>
  <text x="502" y="98" font-family="-apple-system, BlinkMacSystemFont, 'Menlo', monospace" font-size="12" font-weight="600" fill="#10b981" letter-spacing="2">VERIFIED</text>
</svg>'''

with open('docs/second_opinion_wordmark.svg', 'w') as f:
    f.write(svg_content)

# Render high-res PNGs
subprocess.run(['rsvg-convert', '-w', '680', '-h', '130', 'docs/second_opinion_wordmark.svg', '-o', 'docs/second_opinion_wordmark.png'], check=True)
subprocess.run(['rsvg-convert', '-w', '1360', '-h', '260', 'docs/second_opinion_wordmark.svg', '-o', 'docs/second_opinion_wordmark@2x.png'], check=True)

# Also generate a Dead Eye amber version of the wordmark for the active slow-mo state
svg_amber = svg_content.replace('#38bdf8', '#f59e0b').replace('#2563eb', '#d97706').replace('#10b981', '#f59e0b')
with open('docs/second_opinion_wordmark_amber.svg', 'w') as f:
    f.write(svg_amber)
subprocess.run(['rsvg-convert', '-w', '680', '-h', '130', 'docs/second_opinion_wordmark_amber.svg', '-o', 'docs/second_opinion_wordmark_amber.png'], check=True)

print("Generated wordmark logo assets successfully!")
