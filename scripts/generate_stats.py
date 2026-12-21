#!/usr/bin/env python3
"""
Generate animated, Apple-style SVG cards for a GitHub profile README.

Output (in ./assets, one light + one dark file per card):
    banner, about, highlights, stack, learning, overview, heatmap, monthly,
    languages, repos, projects, mission, divider, footer

Usage:
    GITHUB_TOKEN=xxx python scripts/generate_stats.py     # live data
    python scripts/generate_stats.py --demo               # sample data, no token
    python scripts/generate_stats.py --data stats.json    # render from JSON

Only the Python standard library is used.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path

# --------------------------------------------------------------------------- #
# Config - edit these
# --------------------------------------------------------------------------- #
USERNAME = "hackerrorwottt"
NAME = "Shlok Sharma"
PILL = "B.Tech CSE  ·  Newton School of Technology"
TAGLINES = [
    "Building security, AI & VR software.",
    "From RFC crypto to real-time 3D sims.",
    "Exploring full-stack, ML & systems.",
    "Turning ambitious ideas into code.",
]

# Repos excluded from language byte weighting (e.g., committed virtualenv noise).
# Remove "Apex-Intelligence-" once .venv/ is removed from that repo.
EXCLUDE_LANG_REPOS = {"Apex-Intelligence-"}

# Fallback descriptions shown on the Top Repositories card when a repo has no
# GitHub description set yet.
REPO_DESCS = {
    "HashForge": "Zero-dependency pure-JS Argon2id password hashing (RFC 9106).",
    "DrillVR": "AI-driven VR live training drills built with Unity & C#.",
    "Apex-Intelligence-": "Quant trading intelligence backend with RAG, sentiment & FastAPI.",
    "CBRN": "Mobile VR disaster response simulation (MHA Problem Statement 269).",
    "animation-maths": "Eigenvalues & eigenvectors visual derivation in Python.",
    "npmtest": "HashForge Security Suite web demo powered by the hashforge npm package.",
    "maximus-ICR-": "Handwritten text recognition comparing EasyOCR vs TrOCR.",
    "Climatrix": "NEXUS cyberpunk smart-city dashboard with live public APIs.",
    "WAP-GROUP-PROJECT": "Myntra frontend e-commerce clone built with React, Vite & Context API.",
    "ISD_2": "Interactive 2D coin collector arcade game built in Unity (URP 2D).",
}

# Repos preferred when stars/forks are tied so flagship builds appear first.
FEATURED_REPO_ORDER = [
    "HashForge",
    "DrillVR",
    "Apex-Intelligence-",
    "CBRN",
    "maximus-ICR-",
    "Climatrix",
    "animation-maths",
    "npmtest",
    "WAP-GROUP-PROJECT",
]

STACK = [
    ("Languages", "#ff2d20", [
        ("Python", "#3572A5"), ("TypeScript", "#3178c6"), ("JavaScript", "#f1e05a"),
        ("C++", "#f34b7d"), ("C#", "#178600"),
    ]),
    ("Web & APIs", "#d91e2b", [
        ("React", "#61dafb"), ("Next.js", "#8e8e93"), ("Node.js", "#339933"),
        ("FastAPI", "#009688"), ("Express.js", "#8e8e93"),
    ]),
    ("AI, ML & 3D", "#f5a623", [
        ("PyTorch", "#ee4c2c"), ("TensorFlow", "#ff6f00"), ("Unity", "#8e8e93"),
        ("NumPy", "#4dabcf"), ("Pandas", "#e70488"),
    ]),
    ("Tools & Cloud", "#b71c1c", [
        ("Git", "#f05032"), ("GitHub", "#8e8e93"), ("Vercel", "#8e8e93"),
        ("Netlify", "#00c7b7"), ("Figma", "#f24e1e"), ("Blender", "#f5792a"),
    ]),
]

STACK_ICONS = {
    'Python': '<rect width="256" height="256" fill="#242938" rx="60"/><path fill="url(#si0_p0)" d="M127.279 29C76.5066 29 79.6772 51.018 79.6772 51.018L79.7338 73.8284H128.185V80.6772H60.4893C60.4893 80.6772 28 76.9926 28 128.222C28 179.452 56.3573 177.636 56.3573 177.636H73.2812V153.863C73.2812 153.863 72.369 125.506 101.186 125.506H149.24C149.24 125.506 176.239 125.942 176.239 99.4123V55.5461C176.239 55.5461 180.338 29 127.279 29ZM100.563 44.339C105.384 44.339 109.28 48.2351 109.28 53.0556C109.28 57.8761 105.384 61.7723 100.563 61.7723C95.7426 61.7723 91.8465 57.8761 91.8465 53.0556C91.8465 48.2351 95.7426 44.339 100.563 44.339Z"/><path fill="url(#si0_p1)" d="M128.721 227.958C179.493 227.958 176.323 205.941 176.323 205.941L176.266 183.13H127.815V176.281H195.511C195.511 176.281 228 179.966 228 128.736C228 77.5062 199.643 79.323 199.643 79.323H182.719V103.096C182.719 103.096 183.631 131.453 154.814 131.453H106.76C106.76 131.453 79.7607 131.016 79.7607 157.546V201.412C79.7607 201.412 75.6615 227.958 128.721 227.958ZM155.437 212.619C150.616 212.619 146.72 208.723 146.72 203.903C146.72 199.082 150.616 195.186 155.437 195.186C160.257 195.186 164.154 199.082 164.154 203.903C164.154 208.723 160.257 212.619 155.437 212.619Z"/><defs><linearGradient id="si0_p0" x1="47.22" x2="146.333" y1="46.896" y2="145.02" gradientUnits="userSpaceOnUse"><stop stop-color="#387EB8"/><stop offset="1" stop-color="#366994"/></linearGradient><linearGradient id="si0_p1" x1="108.056" x2="214.492" y1="109.905" y2="210.522" gradientUnits="userSpaceOnUse"><stop stop-color="#FFE052"/><stop offset="1" stop-color="#FFC331"/></linearGradient></defs>',
    'TypeScript': '<rect width="256" height="256" rx="60" fill="#3178C6"/><path fill="#fff" d="M56 112h82v18h-30v82H86v-82H56v-18zm147.6 15.6c-6.8-4.7-15.4-7.2-25.2-7.2-15.1 0-26.2 7.2-26.2 19.6 0 11.4 7.7 16.9 22.8 21.8l6.1 2c8.6 2.8 11.6 5.3 11.6 9.8 0 5.3-5.2 8.9-14.2 8.9-8.8 0-16.8-3.2-24-8.8l-7.2 15.3c7.4 5.8 18.2 9.9 30.8 9.9 19.8 0 34.4-9.5 34.4-24.9 0-12.7-7.9-19.2-24.2-24.3l-6.1-2c-7.8-2.5-10.3-4.6-10.3-8.6 0-4.1 3.9-7.1 10.6-7.1 7.6 0 14.3 2.4 20.1 6.3l1-18.7z"/>',
    'JavaScript': '<rect width="256" height="256" rx="60" fill="#F0DB4F"/><path d="M67.3117 213.932L86.9027 202.076C90.6821 208.777 94.1202 214.447 102.367 214.447C110.272 214.447 115.256 211.355 115.256 199.327V117.529H139.314V199.667C139.314 224.584 124.708 235.926 103.398 235.926C84.1533 235.926 72.9819 225.959 67.3113 213.93" fill="#323330"/><path d="M152.381 211.354L171.969 200.013C177.126 208.434 183.828 214.62 195.684 214.62C205.653 214.62 212.009 209.636 212.009 202.762C212.009 194.514 205.479 191.592 194.481 186.782L188.468 184.203C171.111 176.815 159.597 167.535 159.597 147.945C159.597 129.901 173.345 116.153 194.826 116.153C210.12 116.153 221.118 121.481 229.022 135.4L210.291 147.429C206.166 140.04 201.7 137.119 194.826 137.119C187.78 137.119 183.312 141.587 183.312 147.429C183.312 154.646 187.78 157.568 198.09 162.037L204.104 164.614C224.553 173.379 236.067 182.313 236.067 202.418C236.067 224.072 219.055 235.928 196.2 235.928C173.861 235.928 159.426 225.274 152.381 211.354" fill="#323330"/>',
    'C++': '<rect width="256" height="256" fill="#00599C" rx="60"/><path fill="#fff" d="M110.759 210.517C65.1254 210.517 28 173.392 28 127.759C28 82.1254 65.1254 45 110.759 45C140.204 45 167.667 60.8458 182.427 86.3533L146.611 107.079C139.224 94.3111 125.485 86.3793 110.759 86.3793C87.9416 86.3793 69.3793 104.942 69.3793 127.759C69.3793 150.575 87.9416 169.138 110.759 169.138C125.486 169.138 139.225 161.206 146.613 148.436L182.429 169.161C167.669 194.671 140.206 210.517 110.759 210.517Z"/><path fill="#fff" d="M193.517 123.161H184.321V113.965H175.127V123.161H165.931V132.356H175.127V141.552H184.321V132.356H193.517V123.161Z"/><path fill="#fff" d="M228 123.161H218.804V113.965H209.61V123.161H200.414V132.356H209.61V141.552H218.804V132.356H228V123.161Z"/>',
    'C#': '<rect width="256" height="256" rx="60" fill="#512BD4"/><path fill="#fff" d="M112 206c-45 0-80-35-80-78s35-78 80-78c28 0 53 14 68 38l-34 20c-8-12-20-20-34-20-23 0-40 17-40 40s17 40 40 40c15 0 27-8 35-21l34 20c-15 25-40 39-69 39z"/><path fill="#fff" d="M174 96h12l-10 64h-12l10-64zm28 0h12l-10 64h-12l10-64zm-40 16h62l-2 11h-62l2-11zm-4 24h62l-2 11h-62l2-11z"/>',
    'React': '<rect width="256" height="256" fill="#242938" rx="60"/><path fill="#00D8FF" d="M128.001 146.951C138.305 146.951 146.657 138.598 146.657 128.295C146.657 117.992 138.305 109.639 128.001 109.639C117.698 109.639 109.345 117.992 109.345 128.295C109.345 138.598 117.698 146.951 128.001 146.951Z"/><path fill-rule="evenodd" stroke="#00D8FF" stroke-width="8.911" d="M128.002 90.3633C153.05 90.3633 176.319 93.9575 193.864 99.9976C215.003 107.275 228 118.306 228 128.295C228 138.704 214.226 150.423 191.525 157.944C174.363 163.63 151.779 166.598 128.002 166.598C103.624 166.598 80.5389 163.812 63.1834 157.881C41.2255 150.376 28 138.506 28 128.295C28 118.387 40.4096 107.441 61.2515 100.175C78.8617 94.0353 102.705 90.3633 127.998 90.3633H128.002Z" clip-rule="evenodd"/><path fill-rule="evenodd" stroke="#00D8FF" stroke-width="8.911" d="M94.9811 109.438C107.495 87.7402 122.232 69.3783 136.23 57.1971C153.094 42.5206 169.144 36.7728 177.796 41.7623C186.813 46.9623 190.084 64.7496 185.259 88.1712C181.614 105.879 172.9 126.925 161.021 147.523C148.842 168.641 134.897 187.247 121.09 199.315C103.619 214.587 86.7284 220.114 77.8833 215.013C69.3003 210.067 66.0181 193.846 70.1356 172.161C73.6145 153.838 82.3451 131.349 94.977 109.438L94.9811 109.438Z" clip-rule="evenodd"/><path fill-rule="evenodd" stroke="#00D8FF" stroke-width="8.911" d="M95.0123 147.578C82.4633 125.904 73.9194 103.962 70.3531 85.7517C66.0602 63.8109 69.0954 47.0355 77.7401 42.0315C86.7485 36.8163 103.792 42.866 121.674 58.7437C135.194 70.7479 149.077 88.8052 160.99 109.383C173.204 130.481 182.358 151.856 185.919 169.844C190.425 192.608 186.778 210.001 177.941 215.116C169.367 220.08 153.676 214.825 136.945 200.427C122.809 188.263 107.685 169.468 95.0123 147.578Z" clip-rule="evenodd"/>',
    'Next.js': '<rect width="256" height="256" rx="60" fill="#111111"/><circle cx="128" cy="128" r="88" fill="#000" stroke="#fff" stroke-width="10"/><path d="M94 172V88l88 112" stroke="#fff" stroke-width="16" stroke-linecap="round" stroke-linejoin="round" fill="none"/><line x1="162" y1="88" x2="162" y2="142" stroke="#fff" stroke-width="16" stroke-linecap="round"/>',
    'Node.js': '<rect width="256" height="256" fill="#242938" rx="60"/><path fill="#81CD39" d="M119.878 31.1164C124.797 28.3008 131.203 28.2883 136.117 31.1164C160.839 45.0855 185.569 59.0332 210.287 73.0108C214.937 75.6296 218.046 80.8038 217.999 86.1608V170.206C218.034 175.785 214.617 181.083 209.712 183.642C185.071 197.535 160.442 211.444 135.805 225.337C130.786 228.207 124.251 227.986 119.387 224.88C112 220.598 104.6 216.336 97.2121 212.058C95.7022 211.158 94.0004 210.442 92.9345 208.978C93.8766 207.708 95.5618 207.55 96.9309 206.995C100.014 206.014 102.847 204.44 105.679 202.913C106.396 202.423 107.27 202.611 107.957 203.049C114.274 206.671 120.536 210.399 126.874 213.986C128.226 214.767 129.595 213.73 130.751 213.086C154.931 199.419 179.141 185.805 203.318 172.134C204.214 171.703 204.709 170.752 204.636 169.771C204.653 142.046 204.64 114.317 204.645 86.5918C204.747 85.4785 204.103 84.455 203.096 83.999C178.541 70.1702 153.997 56.3205 129.446 42.4882C128.575 41.8893 127.426 41.8878 126.554 42.4837C102.002 56.3205 77.4638 70.1832 52.9124 84.011C51.9092 84.4675 51.236 85.4745 51.3554 86.5918C51.3596 114.317 51.3554 142.046 51.3554 169.775C51.2682 170.756 51.801 171.687 52.6906 172.109C59.2422 175.824 65.8024 179.513 72.3582 183.216C76.0516 185.203 80.5863 186.385 84.6555 184.862C88.2463 183.574 90.7633 179.909 90.6948 176.097C90.7288 148.534 90.6778 120.967 90.7203 93.4078C90.6309 92.1841 91.7912 91.1731 92.981 91.2885C96.1292 91.267 99.281 91.2461 102.429 91.297C103.743 91.267 104.647 92.5847 104.485 93.8174C104.472 121.555 104.519 149.293 104.464 177.03C104.472 184.423 101.435 192.467 94.5973 196.084C86.1737 200.447 75.7619 199.522 67.4399 195.338C60.2355 191.742 53.3603 187.498 46.2838 183.646C41.3661 181.101 37.966 175.782 38.0006 170.207V86.1608C37.949 80.6929 41.1825 75.4248 45.9764 72.8445C70.6133 58.9408 95.2461 45.0261 119.878 31.1164Z"/>',
    'FastAPI': '<rect width="256" height="256" rx="60" fill="#009688"/><circle cx="128" cy="128" r="84" fill="#00796B"/><path d="M138 56L84 140h42l-8 60 54-84h-42l8-60z" fill="#fff"/>',
    'Express.js': '<rect width="256" height="256" fill="#242938" rx="60"/><path fill="#fff" d="M228 182.937C225.089 184.04 221.875 184.037 218.965 182.931C216.056 181.824 213.652 179.69 212.209 176.932C203.146 163.365 193.138 150.41 183.519 137.177L179.348 131.617C167.894 146.963 156.44 161.697 145.987 176.988C144.625 179.624 142.352 181.675 139.59 182.759C136.828 183.844 133.766 183.887 130.975 182.882L173.955 125.223L133.977 73.1236C136.855 72.0845 140.003 72.0702 142.89 73.0832C145.777 74.0962 148.226 76.0744 149.824 78.6838C159.109 92.2506 169.396 105.206 179.626 118.94C189.913 105.317 200.088 92.3062 209.596 78.8506C210.965 76.2574 213.24 74.258 215.988 73.2328C218.735 72.2076 221.764 72.2281 224.497 73.2904L208.984 93.8631C202.034 103.037 195.195 112.267 187.967 121.219C187.384 121.741 186.918 122.379 186.599 123.093C186.28 123.807 186.115 124.58 186.115 125.362C186.115 126.143 186.28 126.916 186.599 127.63C186.918 128.344 187.384 128.982 187.967 129.504C201.256 147.13 214.433 164.811 228 182.937Z"/><path fill="#fff" d="M28 124.5C29.1676 118.94 29.8905 112.879 31.5029 107.208C41.122 73.0129 80.3214 58.7788 107.288 79.9632C123.079 92.3624 127.027 109.933 126.249 129.727H37.2855C35.8399 165.09 61.3611 186.441 93.9994 175.543C99.2938 173.649 104.033 170.467 107.79 166.283C111.547 162.099 114.202 157.045 115.517 151.578C117.241 146.018 120.021 145.073 125.303 146.685C124.433 153.454 122.04 159.938 118.303 165.649C114.567 171.36 109.584 176.149 103.73 179.657C94.0573 184.947 82.96 187.042 72.0247 185.644C61.0894 184.246 50.8763 179.426 42.8457 171.873C34.9011 162.94 30.0973 151.654 29.1676 139.735C29.1676 137.845 28.4448 135.954 28.0556 134.175C28.0185 130.876 28 127.651 28 124.5ZM37.3967 122.109H117.853C117.352 96.4769 101.172 78.2951 79.5986 78.1283C55.5785 77.7947 38.3976 95.5873 37.3411 121.998L37.3967 122.109Z"/>',
    'PyTorch': '<rect width="256" height="256" rx="60" fill="#242938"/><path d="M168 78l-16 16a54 54 0 1 1-76 0l52-52v32l-36 36a32 32 0 1 0 46 0l14-14z" fill="#EE4C2C"/><circle cx="152" cy="60" r="10" fill="#EE4C2C"/>',
    'TensorFlow': '<rect width="256" height="256" rx="60" fill="#242938"/><path d="M124 44L52 86v40l32-19v-8l40-23v128l30-17v-42l26 15v-31l-26-15V76l40 23v8l32 19V86L134 44h-10z" fill="#FF6F00"/>',
    'Unity': '<rect width="256" height="256" rx="60" fill="#242938"/><path d="M128 40l74 42v26l-24 14-18-32-32-18V40zm74 96v38l-74 42v-32l32-18 18-32 24 2zm-148 0l24-2 18 32 32 18v32l-74-42v-38zm0-54l74-42v32L96 90l-18 32-24-14V82z" fill="#fff"/>',
    'NumPy': '<rect width="256" height="256" rx="60" fill="#242938"/><polygon points="128,36 208,80 208,176 128,220 48,176 48,80" fill="#4DABCF"/><polygon points="128,36 208,80 128,124 48,80" fill="#7AC5E0"/><path d="M74 166V96l54 30v70l-18-10v-44l-18-10v44l-18-10z" fill="#fff"/>',
    'Pandas': '<rect width="256" height="256" rx="60" fill="#150458"/><rect x="78" y="46" width="22" height="58" rx="4" fill="#fff"/><rect x="78" y="114" width="22" height="24" rx="4" fill="#FFCA00"/><rect x="78" y="148" width="22" height="62" rx="4" fill="#fff"/><rect x="117" y="76" width="22" height="104" rx="4" fill="#E70488"/><rect x="156" y="46" width="22" height="62" rx="4" fill="#fff"/><rect x="156" y="118" width="22" height="24" rx="4" fill="#E70488"/><rect x="156" y="152" width="22" height="58" rx="4" fill="#fff"/>',
    'Git': '<rect width="256" height="256" fill="#F03C2E" rx="60"/><g clip-path="url(#si_git)"><path fill="#fff" d="M224.225 119.094L136.906 31.775C135.711 30.5787 134.291 29.6298 132.729 28.9824C131.166 28.3349 129.491 28.0017 127.8 28.0017C126.109 28.0017 124.434 28.3349 122.871 28.9824C121.309 29.6298 119.889 30.5787 118.694 31.775L100.569 49.9L123.569 72.9C128.919 71.025 135.044 72.3062 139.306 76.5687C141.335 78.6014 142.752 81.1638 143.394 83.9632C144.036 86.7626 143.878 89.6862 142.937 92.4L165.106 114.569C170.469 112.719 176.656 113.912 180.937 118.206C182.361 119.63 183.49 121.32 184.26 123.18C185.03 125.04 185.426 127.033 185.426 129.046C185.425 131.059 185.029 133.052 184.258 134.912C183.487 136.771 182.358 138.461 180.934 139.884C179.511 141.308 177.821 142.436 175.961 143.206C174.101 143.977 172.108 144.373 170.095 144.372C168.082 144.372 166.088 143.975 164.229 143.205C162.369 142.434 160.679 141.305 159.256 139.881C154.756 135.381 153.644 128.756 155.919 123.212L135.244 102.537V156.944C136.745 157.686 138.116 158.666 139.306 159.844C140.729 161.267 141.858 162.956 142.629 164.816C143.399 166.675 143.795 168.668 143.795 170.681C143.795 172.694 143.399 174.687 142.629 176.546C141.858 178.406 140.729 180.096 139.306 181.519C137.883 182.942 136.193 184.071 134.334 184.841C132.474 185.611 130.481 186.008 128.469 186.008C126.456 186.008 124.463 185.611 122.604 184.841C120.744 184.071 119.054 182.942 117.631 181.519C116.206 180.096 115.076 178.407 114.305 176.548C113.533 174.688 113.136 172.694 113.136 170.681C113.136 168.668 113.533 166.675 114.305 164.815C115.076 162.955 116.206 161.266 117.631 159.844C119.112 158.369 120.756 157.25 122.65 156.5V101.587C120.825 100.837 119.112 99.7312 117.631 98.2437C115.479 96.0943 114.016 93.3526 113.428 90.3684C112.841 87.3841 113.155 84.2924 114.331 81.4875L91.6437 58.8125L31.7687 118.625C30.5716 119.821 29.6219 121.241 28.9739 122.804C28.3259 124.367 27.9924 126.042 27.9924 127.734C27.9924 129.426 28.3259 131.102 28.9739 132.665C29.6219 134.228 30.5716 135.648 31.7687 136.844L119.094 224.156C120.289 225.352 121.709 226.301 123.271 226.949C124.834 227.596 126.509 227.929 128.2 227.929C129.891 227.929 131.566 227.596 133.129 226.949C134.691 226.301 136.111 225.352 137.306 224.156L224.225 137.375C225.422 136.179 226.372 134.759 227.02 133.196C227.668 131.633 228.001 129.958 228.001 128.266C228.001 126.574 227.668 124.898 227.02 123.335C226.372 121.772 225.422 120.352 224.225 119.156"/></g><defs><clipPath id="si_git"><rect width="200" height="200" fill="#fff" transform="translate(28 28)"/></clipPath></defs>',
    'GitHub': '<rect width="256" height="256" rx="60" fill="#242938"/><path d="M128.001 30C72.7791 30 28 74.7708 28 130.001C28 174.184 56.6533 211.668 96.3867 224.891C101.384 225.817 103.219 222.722 103.219 220.081C103.219 217.696 103.126 209.819 103.083 201.463C75.2631 207.512 69.3927 189.664 69.3927 189.664C64.8437 178.105 58.2894 175.032 58.2894 175.032C49.2163 168.825 58.9733 168.953 58.9733 168.953C69.0151 169.658 74.3026 179.258 74.3026 179.258C83.2217 194.546 97.6965 190.126 103.403 187.571C104.301 181.107 106.892 176.696 109.752 174.199C87.5405 171.67 64.1913 163.095 64.1913 124.778C64.1913 113.86 68.0977 104.939 74.4947 97.9362C73.4564 95.4175 70.0335 85.2465 75.4635 71.4722C75.4635 71.4722 83.8609 68.7845 102.971 81.7226C110.948 79.5069 119.502 78.3958 128.001 78.3577C136.499 78.3958 145.061 79.5069 153.052 81.7226C172.139 68.7845 180.525 71.4722 180.525 71.4722C185.968 85.2465 182.544 95.4175 181.505 97.9362C187.917 104.939 191.797 113.86 191.797 124.778C191.797 163.187 168.403 171.644 146.135 174.119C149.722 177.223 152.918 183.308 152.918 192.638C152.918 206.018 152.802 216.787 152.802 220.081C152.802 222.742 154.602 225.86 159.671 224.878C199.383 211.64 228 174.169 228 130.001C228 74.7708 183.227 30 128.001 30Z" fill="white"/>',
    'Vercel': '<rect width="256" height="256" rx="60" fill="#111111"/><polygon points="128,54 206,192 50,192" fill="#ffffff"/>',
    'Netlify': '<rect width="256" height="256" rx="60" fill="#0E1E25"/><polygon points="128,44 212,128 128,212 44,128" fill="none" stroke="#00C7B7" stroke-width="18"/><line x1="86" y1="86" x2="170" y2="170" stroke="#00C7B7" stroke-width="14"/><line x1="170" y1="86" x2="86" y2="170" stroke="#00C7B7" stroke-width="14"/>',
    'Figma': '<rect width="256" height="256" rx="60" fill="#242938"/><rect x="86" y="42" width="42" height="58" rx="21" fill="#F24E1E"/><rect x="128" y="42" width="42" height="58" rx="21" fill="#FF7262"/><rect x="86" y="100" width="42" height="58" rx="21" fill="#A259FF"/><circle cx="149" cy="129" r="21" fill="#1ABCFE"/><path d="M86 179a21 21 0 0 1 21-21h21v21a21 21 0 1 1-42 0z" fill="#0ACF83"/>',
    'Blender': '<rect width="256" height="256" rx="60" fill="#242938"/><circle cx="142" cy="144" r="46" fill="none" stroke="#F5792A" stroke-width="20"/><circle cx="142" cy="144" r="18" fill="#265787"/><line x1="60" y1="128" x2="112" y2="106" stroke="#F5792A" stroke-width="18" stroke-linecap="round"/><line x1="86" y1="68" x2="148" y2="98" stroke="#F5792A" stroke-width="18" stroke-linecap="round"/><line x1="66" y1="176" x2="108" y2="152" stroke="#F5792A" stroke-width="18" stroke-linecap="round"/>',
}

OUT_DIR = Path(__file__).resolve().parent.parent / "assets"

W = 840  # width of every card
PAD = 32
FONT = (
    "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text', "
    "'Helvetica Neue', Helvetica, Arial, sans-serif"
)

IRONMAN_THEME = dict(
    bg="#060203", border="#7a151a", text="#f8f4f4", sub="#b89696",
    tile="#140708", accent="#ff1e1e", green="#f5b800", orange="#d90429",
    heat=["#1c090a", "#520d11", "#991119", "#d91420", "#ff2a1f"],
)

THEMES = {
    "light": IRONMAN_THEME,
    "dark": IRONMAN_THEME,
}

# --------------------------------------------------------------------------- #
# Data
# --------------------------------------------------------------------------- #
GRAPHQL = "https://api.github.com/graphql"


def gql(token: str, query: str, variables: dict | None = None) -> dict:
    req = urllib.request.Request(
        GRAPHQL,
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-stats-generator",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise RuntimeError(json.dumps(payload["errors"], indent=2))
    return payload["data"]


def month_windows(today: date, n: int = 12):
    """Return [(label, start_dt, end_dt)] for the last n calendar months."""
    out = []
    y, m = today.year, today.month
    for i in range(n - 1, -1, -1):
        mm = m - i
        yy = y
        while mm <= 0:
            mm += 12
            yy -= 1
        start = datetime(yy, mm, 1, tzinfo=timezone.utc)
        ny, nm = (yy + 1, 1) if mm == 12 else (yy, mm + 1)
        end = datetime(ny, nm, 1, tzinfo=timezone.utc) - timedelta(seconds=1)
        end = min(end, datetime.now(timezone.utc))
        out.append((start.strftime("%b"), start, end))
    return out


def iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def streaks(days: list[tuple[str, int]]) -> tuple[int, int]:
    days = sorted(days)
    longest = run = 0
    for _, c in days:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    current = 0
    seq = days[:]
    if seq and seq[-1][1] == 0:  # today may not have activity yet
        seq = seq[:-1]
    for _, c in reversed(seq):
        if c > 0:
            current += 1
        else:
            break
    return current, longest


def repo_sort_key(r: dict):
    name = r["name"]
    featured_idx = FEATURED_REPO_ORDER.index(name) if name in FEATURED_REPO_ORDER else len(FEATURED_REPO_ORDER)
    return (-r["stargazerCount"], -r["forkCount"], featured_idx, name.lower())


def fetch_live(token: str) -> dict:
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=364)
    months = month_windows(now.date())

    aliases = "\n".join(
        f'm{i}: contributionsCollection(from: "{iso(s)}", to: "{iso(e)}") '
        "{ totalCommitContributions totalPullRequestContributions totalIssueContributions }"
        for i, (_, s, e) in enumerate(months)
    )
    query = f"""
    query($login: String!, $from: DateTime!, $to: DateTime!) {{
      user(login: $login) {{
        name
        followers {{ totalCount }}
        following {{ totalCount }}
        pullRequests {{ totalCount }}
        issues {{ totalCount }}
        repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC,
                     first: 100, orderBy: {{field: PUSHED_AT, direction: DESC}}) {{
          totalCount
          nodes {{
            name description stargazerCount forkCount pushedAt
            primaryLanguage {{ name color }}
            languages(first: 10, orderBy: {{field: SIZE, direction: DESC}}) {{
              edges {{ size node {{ name color }} }}
            }}
          }}
        }}
        year: contributionsCollection(from: $from, to: $to) {{
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          totalPullRequestReviewContributions
          contributionCalendar {{
            totalContributions
            weeks {{ contributionDays {{ date contributionCount weekday }} }}
          }}
        }}
        {aliases}
      }}
    }}"""
    u = gql(token, query, {"login": USERNAME, "from": iso(start), "to": iso(now)})["user"]

    repos = sorted(u["repositories"]["nodes"], key=repo_sort_key)
    lang_size: dict[str, list] = {}
    for r in repos:
        if r["name"] in EXCLUDE_LANG_REPOS:
            continue
        for e in r["languages"]["edges"]:
            n = e["node"]
            slot = lang_size.setdefault(n["name"], [0, n["color"] or "#8e8e93"])
            slot[0] += e["size"]
    languages = sorted(((k, v[1], v[0]) for k, v in lang_size.items()), key=lambda x: -x[2])

    weeks = [
        [(d["date"], d["contributionCount"], d["weekday"]) for d in w["contributionDays"]]
        for w in u["year"]["contributionCalendar"]["weeks"]
    ]
    flat = [(d, c) for w in weeks for d, c, _ in w]
    cur, lng = streaks(flat)

    return dict(
        name=u["name"] or NAME,
        followers=u["followers"]["totalCount"],
        following=u["following"]["totalCount"],
        public_repos=u["repositories"]["totalCount"],
        stars=sum(r["stargazerCount"] for r in repos),
        forks=sum(r["forkCount"] for r in repos),
        commits=u["year"]["totalCommitContributions"],
        prs=u["year"]["totalPullRequestContributions"],
        issues=u["year"]["totalIssueContributions"],
        reviews=u["year"]["totalPullRequestReviewContributions"],
        contributions=u["year"]["contributionCalendar"]["totalContributions"],
        prs_total=u["pullRequests"]["totalCount"],
        issues_total=u["issues"]["totalCount"],
        weeks=weeks,
        months=[
            dict(
                label=label,
                commits=u[f"m{i}"]["totalCommitContributions"],
                prs=u[f"m{i}"]["totalPullRequestContributions"],
                issues=u[f"m{i}"]["totalIssueContributions"],
            )
            for i, (label, _, _) in enumerate(months)
        ],
        languages=languages,
        top_repos=[
            dict(
                name=r["name"],
                desc=r["description"] or REPO_DESCS.get(r["name"], ""),
                stars=r["stargazerCount"],
                forks=r["forkCount"],
                lang=(r["primaryLanguage"] or {}).get("name", ""),
                color=(r["primaryLanguage"] or {}).get("color") or "#8e8e93",
            )
            for r in repos[:5]
        ],
        current_streak=cur,
        longest_streak=lng,
        updated=now.strftime("%d %b %Y"),
    )


def fake_data() -> dict:
    rnd = random.Random(42)
    today = date.today()
    first = today - timedelta(days=364)
    first -= timedelta(days=(first.weekday() + 1) % 7)  # back to Sunday
    weeks, d = [], first
    while d <= today:
        wk = []
        for wd in range(7):
            if d <= today:
                busy = 1.0 + 1.5 * (d.month in (4, 10, 11))
                c = 0 if rnd.random() < 0.45 else int(rnd.random() ** 2 * 8 * busy)
                wk.append((d.isoformat(), c, wd))
            d += timedelta(days=1)
        weeks.append(wk)
    flat = [(a, b) for w in weeks for a, b, _ in w]
    cur, lng = streaks(flat)
    months = [
        dict(label=lab, commits=rnd.randint(5, 65), prs=rnd.randint(0, 6), issues=rnd.randint(0, 4))
        for lab, _, _ in month_windows(today)
    ]
    return dict(
        name=NAME, followers=0, following=1, public_repos=23, stars=0, forks=0,
        commits=sum(m["commits"] for m in months), prs=sum(m["prs"] for m in months),
        issues=sum(m["issues"] for m in months), reviews=0,
        contributions=sum(c for _, c in flat), prs_total=0, issues_total=0,
        weeks=weeks, months=months,
        languages=[
            ("JavaScript", "#f1e05a", 42), ("TypeScript", "#3178c6", 20),
            ("C#", "#178600", 18), ("Python", "#3572A5", 10),
            ("HTML", "#e34c26", 6), ("CSS", "#563d7c", 4),
        ],
        top_repos=[
            dict(name="HashForge", desc=REPO_DESCS["HashForge"],
                 stars=0, forks=0, lang="JavaScript", color="#f1e05a"),
            dict(name="DrillVR", desc=REPO_DESCS["DrillVR"],
                 stars=0, forks=0, lang="C#", color="#178600"),
            dict(name="Apex-Intelligence-", desc=REPO_DESCS["Apex-Intelligence-"],
                 stars=0, forks=0, lang="Python", color="#3572A5"),
            dict(name="CBRN", desc=REPO_DESCS["CBRN"],
                 stars=0, forks=0, lang="C#", color="#178600"),
            dict(name="maximus-ICR-", desc=REPO_DESCS["maximus-ICR-"],
                 stars=0, forks=0, lang="Python", color="#3572A5"),
        ],
        current_streak=cur, longest_streak=lng, updated=today.strftime("%d %b %Y"),
    )


# --------------------------------------------------------------------------- #
# SVG helpers
# --------------------------------------------------------------------------- #
def fmt(n: int) -> str:
    return f"{n:,}"


def short(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def base_css(t: dict) -> str:
    return f"""
  text {{ font-family: {FONT}; fill: {t['text']}; }}
  .sub {{ fill: {t['sub']}; }}
  .fade {{ animation: fade .7s cubic-bezier(.2,.8,.2,1) both; }}
  .rise {{ animation: rise .8s cubic-bezier(.2,.8,.2,1) both; }}
  @keyframes fade {{ from {{ opacity: 0; }} }}
  @keyframes rise {{ from {{ opacity: 0; transform: translateY(10px); }} }}
  @keyframes loopgrow {{ 0% {{ transform: scaleY(0); }} 14% {{ transform: scaleY(1); }} 100% {{ transform: scaleY(1); }} }}
  @keyframes loopgrowx {{ 0% {{ transform: scaleX(0); }} 14% {{ transform: scaleX(1); }} 100% {{ transform: scaleX(1); }} }}
  @keyframes loopdraw {{ 0% {{ stroke-dashoffset: 1; }} 28% {{ stroke-dashoffset: 0; }} 100% {{ stroke-dashoffset: 0; }} }}
  @keyframes looppop {{ 0%, 6% {{ opacity: 0; transform: translateY(8px); }} 18%, 100% {{ opacity: 1; transform: none; }} }}
  @keyframes loopfade {{ 0%, 8% {{ opacity: 0; }} 20%, 100% {{ opacity: 1; }} }}
  @keyframes wave {{ 0%, 50%, 100% {{ transform: scale(1); opacity: 1; }} 64% {{ transform: scale(.45); opacity: .55; }} 78% {{ transform: scale(1.08); opacity: 1; }} }}
  @keyframes pulse {{ 0%, 100% {{ transform: scale(1); opacity: 1; }} 50% {{ transform: scale(1.9); opacity: .45; }} }}
  @keyframes bob {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-3px); }} }}
  @keyframes sweep {{ 0% {{ transform: translateX(-90px) skewX(-18deg); }} 35%, 100% {{ transform: translateX(460px) skewX(-18deg); }} }}
  @keyframes sweepwide {{ 0% {{ transform: translateX(-160px) skewX(-18deg); }} 45%, 100% {{ transform: translateX(960px) skewX(-18deg); }} }}
  @keyframes twinkle {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .35; }} }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
  @keyframes spinrev {{ to {{ transform: rotate(-360deg); }} }}
  @keyframes slidewave {{ 0% {{ transform: translateX(0); }} 100% {{ transform: translateX(-420px); }} }}
  @keyframes barsway {{ 0%, 100% {{ transform: scaleY(.35); }} 50% {{ transform: scaleY(1); }} }}
  @keyframes glide {{ 0% {{ transform: translateX(-140px); opacity: 0; }} 15%, 85% {{ opacity: 1; }} 100% {{ transform: translateX(920px); opacity: 0; }} }}
  @keyframes scanline {{ 0% {{ transform: translateY(-24px); opacity: 0; }} 20%, 80% {{ opacity: .16; }} 100% {{ transform: translateY(360px); opacity: 0; }} }}
"""


def wrap(w: int, h: int, css: str, body: str, t: dict, card: bool = True) -> str:
    frame = (
        f'<defs><linearGradient id="imTop" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity=".1"/>'
        f'<stop offset=".5" stop-color="{t["accent"]}" stop-opacity=".9"/>'
        f'<stop offset="1" stop-color="{t["green"]}" stop-opacity=".15"/>'
        f'</linearGradient></defs>'
        f'<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="22" '
        f'fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1.5"/>'
        f'<rect x="28" y="0.75" width="{w-56}" height="2.2" rx="1.1" fill="url(#imTop)"/>'
        if card else ""
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img">\n<style>{base_css(t)}{css}</style>\n'
        f"{frame}\n{body}\n</svg>\n"
    )


def heading(title: str, subtitle: str) -> str:
    return (
        f'<text x="{PAD}" y="46" font-size="21" font-weight="600" letter-spacing="-.4" '
        f'class="fade">{escape(title)}</text>'
        f'<text x="{PAD}" y="68" font-size="13" class="sub fade" '
        f'style="animation-delay:.1s">{escape(subtitle)}</text>'
    )


# --------------------------------------------------------------------------- #
# Cards
# --------------------------------------------------------------------------- #
def card_banner(d: dict, t: dict) -> str:
    h, n = 240, len(TAGLINES)
    slot = 4.0
    total = slot * n
    p = 100 / n
    x0 = PAD + 8
    css = f"""
  .orb1 {{ animation: drift1 12s ease-in-out infinite alternate; }}
  .orb2 {{ animation: drift2 15s ease-in-out infinite alternate; }}
  @keyframes drift1 {{ to {{ transform: translate(150px, 40px); }} }}
  @keyframes drift2 {{ to {{ transform: translate(-170px, -30px); }} }}
  @keyframes float {{ 0%, 100% {{ transform: translateY(0); opacity: .25; }} 50% {{ transform: translateY(-18px); opacity: .8; }} }}
  .dot {{ animation: float 5s ease-in-out infinite; }}
  .tag {{ opacity: 0; animation: cycle {total}s linear infinite both; }}
  @keyframes cycle {{
    0% {{ opacity: 0; }}
    {p*.02:.2f}% {{ opacity: 1; }}
    {p*.94:.2f}% {{ opacity: 1; }}
    {p*.99:.2f}% {{ opacity: 0; }}
    100% {{ opacity: 0; }}
  }}
  @keyframes blink {{ 50% {{ opacity: 0; }} }}
  .cur {{ animation-name: blink; }}
  .pill {{ fill: {t['tile']}; stroke: {t['border']}; }}
  .ring1 {{ transform-origin: 730px 116px; animation: spin 28s linear infinite; }}
  .ring2 {{ transform-origin: 730px 116px; animation: spinrev 18s linear infinite; }}
  .wave1 {{ animation: slidewave 7s linear infinite; }}
  .wave2 {{ animation: slidewave 11s linear infinite reverse; }}
"""
    tags, defs = [], []
    for i, line in enumerate(TAGLINES):
        ew = len(line) * 10.6
        delay = i * slot
        css += f"""
  @keyframes type{i} {{ 0% {{ transform: scaleX(0); }} {p*.55:.2f}% {{ transform: scaleX(1); }} 100% {{ transform: scaleX(1); }} }}
  @keyframes move{i} {{ 0% {{ transform: translateX(0); }} {p*.55:.2f}% {{ transform: translateX({ew:.0f}px); }} 100% {{ transform: translateX({ew:.0f}px); }} }}
  .ty{i} {{ transform-box: fill-box; transform-origin: 0 50%; animation: type{i} {total}s steps({len(line)}, end) {delay}s infinite both; }}
  .mv{i} {{ animation: move{i} {total}s steps({len(line)}, end) {delay}s infinite both, blink .9s steps(2) infinite; }}
"""
        defs.append(f'<clipPath id="tp{i}"><rect class="ty{i}" x="{x0}" y="168" width="{ew+10:.0f}" height="38"/></clipPath>')
        tags.append(
            f'<g class="tag" style="animation-delay:{delay}s">'
            f'<text x="{x0}" y="196" font-size="22" font-weight="500" clip-path="url(#tp{i})" style="fill:{t["sub"]}">{escape(line)}</text>'
            f'<rect class="mv{i}" x="{x0}" y="174" width="2.5" height="26" rx="1.2" fill="{t["accent"]}"/></g>'
        )
    pill_w = 34 + len(PILL) * 6.8
    dots = "".join(
        f'<circle class="dot" cx="{cx}" cy="{cy}" r="{r}" fill="{col}" style="animation-delay:{dl}s;animation-duration:{du}s"/>'
        for cx, cy, r, col, dl, du in (
            (520, 150, 3, t["accent"], 0, 5), (600, 95, 4, t["green"], 1.2, 6.5), (690, 170, 2.5, t["accent"], .6, 4.5),
            (740, 80, 3.5, t["orange"], 2, 7), (800, 140, 2.5, t["green"], 1.6, 5.5), (470, 70, 2.5, t["orange"], 2.6, 6),
            (555, 45, 2, t["accent"], .9, 5.2), (645, 195, 2, t["green"], 1.8, 6.1), (785, 55, 2, t["accent"], .3, 4.8),
        )
    )
    stars = "".join(
        f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{t["sub"]}" opacity=".35" style="animation:twinkle {sd}s ease-in-out {sl}s infinite"/>'
        for sx, sy, sr, sd, sl in (
            (440, 36, 1.3, 2.4, 0), (500, 118, 1.4, 3.1, .5), (580, 168, 1.2, 2.7, 1.1),
            (635, 52, 1.5, 3.4, .3), (710, 128, 1.2, 2.2, .9), (775, 182, 1.4, 2.9, 1.4),
            (812, 92, 1.3, 3.2, .7), (415, 192, 1.2, 2.6, 1.2),
        )
    )
    grid_lines = "".join(
        f'<line x1="{gx}" y1="0" x2="{gx}" y2="{h}" stroke="{t["border"]}" stroke-width=".6" opacity=".32"/>'
        for gx in range(440, W, 48)
    ) + "".join(
        f'<line x1="420" y1="{gy}" x2="{W}" y2="{gy}" stroke="{t["border"]}" stroke-width=".6" opacity=".32"/>'
        for gy in range(36, h, 48)
    )
    telem = "".join(
        f'<rect x="{W-62+i*6}" y="38" width="3" height="14" rx="1.5" fill="{col}" opacity=".8" '
        f'style="transform-box:fill-box;transform-origin:50% 100%;animation:barsway {1.0+(i%3)*.22:.2f}s ease-in-out {i*.13:.2f}s infinite"/>'
        for i, col in enumerate((t["accent"], t["green"], t["orange"], t["accent"], t["green"]))
    )
    wave_path1 = (
        f"M0,222 Q105,204 210,222 T420,222 T630,222 T840,222 T1050,222 T1260,222 "
        f"L1260,{h} L0,{h} Z"
    )
    wave_path2 = (
        f"M0,228 Q105,238 210,228 T420,228 T630,228 T840,228 T1050,228 T1260,228 "
        f"L1260,{h} L0,{h} Z"
    )
    body = f"""
<defs>
  <radialGradient id="g1"><stop offset="0" stop-color="{t['accent']}" stop-opacity=".36"/><stop offset="1" stop-color="{t['accent']}" stop-opacity="0"/></radialGradient>
  <radialGradient id="g2"><stop offset="0" stop-color="{t['green']}" stop-opacity=".30"/><stop offset="1" stop-color="{t['green']}" stop-opacity="0"/></radialGradient>
  <linearGradient id="bgline" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{t['accent']}"/><stop offset=".5" stop-color="{t['green']}"/><stop offset="1" stop-color="{t['orange']}"/>
  </linearGradient>
  <clipPath id="cl"><rect width="{W}" height="{h}" rx="22"/></clipPath>
  <clipPath id="pl"><rect x="{x0}" y="34" width="{pill_w:.0f}" height="28" rx="14"/></clipPath>
  <clipPath id="ul"><rect x="{x0}" y="152" width="220" height="3" rx="1.5"/></clipPath>
  {''.join(defs)}
</defs>
<g clip-path="url(#cl)">
  {grid_lines}
  <g class="orb1"><circle cx="520" cy="60" r="210" fill="url(#g1)"/></g>
  <g class="orb2"><circle cx="760" cy="200" r="190" fill="url(#g2)"/></g>
  <g class="ring1" opacity=".36">
    <circle cx="730" cy="116" r="88" fill="none" stroke="{t['accent']}" stroke-width="1.3" stroke-dasharray="6 8"/>
    <circle cx="818" cy="116" r="4" fill="{t['accent']}"/>
  </g>
  <g class="ring2" opacity=".40">
    <circle cx="730" cy="116" r="56" fill="none" stroke="{t['green']}" stroke-width="1.3" stroke-dasharray="4 6"/>
    <circle cx="674" cy="116" r="3.5" fill="{t['green']}"/>
  </g>
  <path class="wave1" d="{wave_path1}" fill="{t['accent']}" opacity=".11"/>
  <path class="wave2" d="{wave_path2}" fill="{t['green']}" opacity=".10"/>
  {stars}
  {dots}
</g>
<rect class="pill rise" x="{x0}" y="34" width="{pill_w:.0f}" height="28" rx="14"/>
<g clip-path="url(#pl)"><rect x="{x0}" y="34" width="56" height="28" fill="{t['accent']}" opacity=".16" style="animation:sweep 5.5s ease-in-out 1s infinite"/></g>
<circle class="rise" cx="{x0+16}" cy="48" r="4" fill="{t['green']}" style="transform-box:fill-box;transform-origin:center;animation:pulse 2.2s ease-in-out infinite"/>
<text class="rise sub" x="{x0+28}" y="52.5" font-size="12.5" font-weight="500" style="animation-delay:.1s">{escape(PILL)}</text>
{telem}
<text class="rise" x="{PAD+6}" y="138" font-size="58" font-weight="700" letter-spacing="-2" style="animation-delay:.2s">{escape(d['name'])}</text>
<rect x="{x0}" y="152" width="220" height="3" rx="1.5" fill="url(#bgline)" opacity=".85" style="transform-box:fill-box;transform-origin:0 50%;animation:loopgrowx 9s cubic-bezier(.2,.8,.2,1) .2s infinite both"/>
<g clip-path="url(#ul)"><rect x="{x0}" y="152" width="48" height="3" fill="#ffffff" opacity=".6" style="animation:sweep 4.5s ease-in-out 1.2s infinite"/></g>
{''.join(tags)}
"""
    return wrap(W, h, css, body, t, card=True)


def card_overview(d: dict, t: dict) -> str:
    h = 330
    tiles = [
        ("Commits", d["commits"], "last 12 months", t["accent"]),
        ("Pull requests", d["prs"], f"{fmt(d['prs_total'])} all time", t["green"]),
        ("Issues", d["issues"], f"{fmt(d['issues_total'])} all time", t["orange"]),
        ("Reviews", d["reviews"], "last 12 months", t["accent"]),
        ("Repositories", d["public_repos"], "public, original", t["green"]),
        ("Stars earned", d["stars"], f"{fmt(d['forks'])} forks", t["orange"]),
        ("Followers", d["followers"], f"{fmt(d['following'])} following", t["accent"]),
        ("Current streak", d["current_streak"], f"longest {fmt(d['longest_streak'])} days", t["green"]),
    ]
    tw, th, gap = 182, 104, 16
    defs, out = [], [heading("GitHub at a glance", f"@{USERNAME}  ·  updated {d['updated']}")]
    for i, (label, val, note, color) in enumerate(tiles):
        r, c = divmod(i, 4)
        x, y = PAD + c * (tw + gap), 92 + r * (th + gap)
        defs.append(f'<clipPath id="tc{i}"><rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="16"/></clipPath>')
        out.append(
            f'<g class="rise" style="animation-delay:{.15+i*.07:.2f}s">'
            f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="16" fill="{t["tile"]}"/>'
            f'<g clip-path="url(#tc{i})"><rect x="{x}" y="{y}" width="52" height="{th}" fill="{color}" opacity=".15" '
            f'style="animation:sweep 6s ease-in-out {1+i*.45:.2f}s infinite"/>'
            f'<rect x="{x}" y="{y+th-3}" width="{tw}" height="3" fill="{color}" opacity=".55" '
            f'style="transform-box:fill-box;transform-origin:0 50%;animation:loopgrowx 9s cubic-bezier(.2,.8,.2,1) {.2+i*.08:.2f}s infinite both"/></g>'
            f'<circle cx="{x+20}" cy="{y+24}" r="4" fill="{color}" '
            f'style="transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-in-out {i*.3:.1f}s infinite"/>'
            f'<text x="{x+32}" y="{y+28}" font-size="12.5" font-weight="500" class="sub">{escape(label)}</text>'
            f'<text x="{x+18}" y="{y+68}" font-size="36" font-weight="600" letter-spacing="-1" '
            f'style="animation:bob 4s ease-in-out {i*.25:.2f}s infinite">{fmt(val)}</text>'
            f'<text x="{x+18}" y="{y+90}" font-size="12" class="sub">{escape(note)}</text></g>'
        )
    return wrap(W, h, "", f"<defs>{''.join(defs)}</defs>" + "\n".join(out), t)


def card_heatmap(d: dict, t: dict) -> str:
    cell, gap = 11, 3
    step = cell + gap
    weeks = d["weeks"]
    x0, y0 = PAD + 28, 112
    h = y0 + 7 * step + 62
    counts = [c for w in weeks for _, c, _ in w]
    mx = max(counts) if counts else 1

    def level(c: int) -> int:
        if c <= 0:
            return 0
        q = c / mx
        return 1 if q <= .25 else 2 if q <= .5 else 3 if q <= .75 else 4

    out = [heading(
        f"{fmt(d['contributions'])} contributions in the last year",
        f"Current streak {d['current_streak']} day{'s' if d['current_streak'] != 1 else ''}  ·  longest {d['longest_streak']} day{'s' if d['longest_streak'] != 1 else ''}",
    )]
    last_label_x = -99
    prev_month = None
    for wi, wk in enumerate(weeks):
        if not wk:
            continue
        x = x0 + wi * step
        month = wk[0][0][5:7]
        if month != prev_month:
            if x - last_label_x >= 40:
                name = datetime.strptime(wk[0][0], "%Y-%m-%d").strftime("%b")
                out.append(f'<text x="{x}" y="{y0-10}" font-size="11" class="sub fade">{name}</text>')
                last_label_x = x
            prev_month = month
        for ds, c, wd in wk:
            lv = level(c)
            tip = f"{c} contribution{'s' if c != 1 else ''} on {ds}"
            out.append(
                f'<rect x="{x}" y="{y0 + wd*step}" width="{cell}" height="{cell}" rx="3" fill="{t["heat"][lv]}" '
                f'style="transform-box:fill-box;transform-origin:center;'
                f'animation:fade .5s ease {.2 + wi*.018:.3f}s both, wave 6s ease-in-out {1.5 + wi*.07 + wd*.015:.3f}s infinite">'
                f"<title>{tip}</title></rect>"
            )
    for wd, lab in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="{PAD}" y="{y0 + wd*step + 9.5}" font-size="10.5" class="sub">{lab}</text>')
    ly = y0 + 7 * step + 28
    lx = W - PAD - (5 * step + 70)
    out.append(f'<text x="{lx}" y="{ly+9}" font-size="11" class="sub">Less</text>')
    for i in range(5):
        out.append(f'<rect x="{lx+34+i*step}" y="{ly}" width="{cell}" height="{cell}" rx="3" fill="{t["heat"][i]}"/>')
    out.append(f'<text x="{lx+34+5*step+4}" y="{ly+9}" font-size="11" class="sub">More</text>')
    return wrap(W, h, "", "\n".join(out), t)


def card_monthly(d: dict, t: dict) -> str:
    months = d["months"]
    h = 470
    cx0, cw = PAD, W - 2 * PAD
    n = len(months)
    slot = cw / n
    bw = 26
    out = [heading("Monthly activity", "Commits, pull requests and issues over the last 12 months")]

    # --- commits bars
    top, bottom = 116, 270
    ch = bottom - top
    mx = max([m["commits"] for m in months] + [1])
    out.append(f'<text x="{cx0}" y="96" font-size="12" font-weight="600" fill="{t["accent"]}" style="fill:{t["accent"]}">Commits</text>')
    for g in range(4):
        y = top + ch * g / 3
        out.append(f'<line x1="{cx0}" x2="{cx0+cw}" y1="{y:.1f}" y2="{y:.1f}" stroke="{t["border"]}" stroke-width=".6" stroke-dasharray="2 4"/>')
    for i, m in enumerate(months):
        bh = max(3, ch * m["commits"] / mx)
        x = cx0 + i * slot + (slot - bw) / 2
        y = bottom - bh
        out.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{bh:.1f}" rx="7" fill="{t["accent"]}" '
            f'style="transform-box:fill-box;transform-origin:50% 100%;animation:loopgrow 9s cubic-bezier(.2,.8,.2,1) {.2+i*.06:.2f}s infinite both">'
            f'<title>{m["commits"]} commits in {m["label"]}</title></rect>'
            f'<text x="{x+bw/2:.1f}" y="{y-7:.1f}" font-size="11" font-weight="500" text-anchor="middle" '
            f'style="animation:looppop 9s ease {.3+i*.06:.2f}s infinite both">{m["commits"]}</text>'
            f'<text x="{x+bw/2:.1f}" y="{bottom+18}" font-size="11" class="sub" text-anchor="middle">{m["label"]}</text>'
        )

    # --- PR / issue lines
    ltop, lbot = 328, 420
    lh = lbot - ltop
    lmx = max([max(m["prs"], m["issues"]) for m in months] + [1])
    out.append(f'<text x="{cx0}" y="316" font-size="12" font-weight="600" style="fill:{t["green"]}">Pull requests</text>')
    out.append(f'<text x="{cx0+100}" y="316" font-size="12" font-weight="600" style="fill:{t["orange"]}">Issues</text>')
    out.append(f'<line x1="{cx0}" x2="{cx0+cw}" y1="{lbot}" y2="{lbot}" stroke="{t["border"]}" stroke-width=".8"/>')
    for key, color, delay in (("prs", t["green"], .5), ("issues", t["orange"], .8)):
        pts = [
            (cx0 + i * slot + slot / 2, lbot - lh * m[key] / lmx) for i, m in enumerate(months)
        ]
        path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(
            f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linecap="round" '
            f'stroke-linejoin="round" pathLength="1" stroke-dasharray="1" '
            f'style="animation:loopdraw 9s ease {delay}s infinite both"/>'
        )
        for (x, y), m in zip(pts, months):
            out.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="{t["bg"]}" stroke="{color}" '
                f'stroke-width="2" style="animation:loopfade 9s ease {delay+.4}s infinite both"><title>{m[key]} in {m["label"]}</title></circle>'
            )
    for i, m in enumerate(months):
        out.append(f'<text x="{cx0 + i*slot + slot/2:.1f}" y="{lbot+18}" font-size="11" class="sub" text-anchor="middle">{m["label"]}</text>')
    return wrap(W, h, "", "\n".join(out), t)


def card_languages(d: dict, t: dict) -> str:
    langs = d["languages"][:6] or [("-", "#8e8e93", 1)]
    total = sum(s for _, _, s in d["languages"]) or 1
    rest = total - sum(s for _, _, s in langs)
    if rest > 0:
        langs = langs + [("Other", "#8e8e93", rest)]
    h = 128 + ((len(langs) + 1) // 2) * 30 + 30
    bar_y, bar_h, bar_w = 92, 12, W - 2 * PAD
    out = [heading("Languages", "Share of code across public repositories"),
           f'<defs><clipPath id="lb"><rect x="{PAD}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6"/></clipPath></defs>',
           f'<rect x="{PAD}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6" fill="{t["tile"]}"/>',
           '<g clip-path="url(#lb)">']
    x = PAD
    for i, (name, color, size) in enumerate(langs):
        w = bar_w * size / total
        out.append(
            f'<rect x="{x:.1f}" y="{bar_y}" width="{max(w-2,1):.1f}" height="{bar_h}" fill="{color}" '
            f'style="transform-box:fill-box;transform-origin:0 50%;animation:loopgrowx 9s cubic-bezier(.2,.8,.2,1) {.15+i*.1:.2f}s infinite both"/>'
        )
        x += w
    out.append(
        f'<rect x="{PAD}" y="{bar_y}" width="90" height="{bar_h}" fill="#ffffff" opacity=".28" '
        f'style="animation:sweepwide 5.5s ease-in-out 1.4s infinite"/>'
    )
    out.append("</g>")
    for i, (name, color, size) in enumerate(langs):
        r, c = divmod(i, 2)
        lx, ly = PAD + c * (bar_w // 2), 140 + r * 30
        out.append(
            f'<g style="animation:looppop 9s ease {.4+i*.08:.2f}s infinite both">'
            f'<circle cx="{lx+6}" cy="{ly}" r="5.5" fill="{color}" style="transform-box:fill-box;transform-origin:center;animation:pulse 3s ease-in-out {i*.4:.1f}s infinite"/>'
            f'<text x="{lx+20}" y="{ly+4.5}" font-size="14" font-weight="500">{escape(name)}</text>'
            f'<text x="{lx+bar_w//2-24}" y="{ly+4.5}" font-size="13" class="sub" text-anchor="end">{100*size/total:.1f}%</text></g>'
        )
    return wrap(W, h, "", "\n".join(out), t)


def card_repos(d: dict, t: dict) -> str:
    repos = d["top_repos"]
    row = 58
    h = 96 + len(repos) * row + 14
    defs, out = [], [heading("Top repositories", "Flagship & active original work")]
    for i, r in enumerate(repos):
        y = 96 + i * row
        defs.append(f'<clipPath id="rc{i}"><rect x="{PAD}" y="{y}" width="{W-2*PAD}" height="{row-10}" rx="14"/></clipPath>')
        out.append(
            f'<g style="animation:looppop 9s ease {.15+i*.1:.2f}s infinite both">'
            f'<rect x="{PAD}" y="{y}" width="{W-2*PAD}" height="{row-10}" rx="14" fill="{t["tile"]}"/>'
            f'<g clip-path="url(#rc{i})"><rect x="{PAD}" y="{y}" width="84" height="{row-10}" fill="{t["accent"]}" opacity=".10" '
            f'style="animation:sweepwide 6.5s ease-in-out {1.0+i*.45:.2f}s infinite"/></g>'
            f'<text x="{PAD+18}" y="{y+21}" font-size="14.5" font-weight="600" style="fill:{t["accent"]}">{escape(r["name"])}</text>'
            f'<text x="{PAD+18}" y="{y+38}" font-size="12" class="sub">{escape(short(r["desc"] or "No description yet", 72))}</text>'
            f'<circle cx="{W-PAD-206}" cy="{y+(row-10)/2}" r="5" fill="{r["color"]}" '
            f'style="transform-box:fill-box;transform-origin:center;animation:pulse 3s ease-in-out {i*.35:.2f}s infinite"/>'
            f'<text x="{W-PAD-195}" y="{y+(row-10)/2+4.5}" font-size="12.5" class="sub">{escape(r["lang"] or "—")}</text>'
            f'<text x="{W-PAD-82}" y="{y+(row-10)/2+4.5}" font-size="12.5" class="sub" style="animation:twinkle 2.6s ease-in-out {i*.35:.2f}s infinite">★ {r["stars"]}</text>'
            f'<text x="{W-PAD-40}" y="{y+(row-10)/2+4.5}" font-size="12.5" class="sub">⑂ {r["forks"]}</text></g>'
        )
    return wrap(W, h, "", f"<defs>{''.join(defs)}</defs>" + "\n".join(out), t)


def card_stack(d: dict, t: dict) -> str:
    bw, bh, gap = 380, 138, 16
    h = 92 + 2 * bh + gap + 24
    defs, out = [], [heading("Tech stack", "Languages, frameworks, AI/ML, 3D & cloud tools")]
    item_idx = 0
    for i, (cat, cat_color, items) in enumerate(STACK):
        r, c = divmod(i, 2)
        bx, by = PAD + c * (bw + gap), 92 + r * (bh + gap)
        defs.append(f'<clipPath id="sc{i}"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="16"/></clipPath>')
        out.append(
            f'<g class="rise" style="animation-delay:{.12+i*.08:.2f}s">'
            f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="16" fill="{t["tile"]}"/>'
            f'<g clip-path="url(#sc{i})"><rect x="{bx}" y="{by}" width="52" height="{bh}" fill="{cat_color}" opacity=".10" '
            f'style="animation:sweep 7s ease-in-out {1.2+i*.5:.2f}s infinite"/></g>'
            f'<circle cx="{bx+20}" cy="{by+24}" r="4" fill="{cat_color}" '
            f'style="transform-box:fill-box;transform-origin:center;animation:pulse 2.6s ease-in-out {i*.35:.2f}s infinite"/>'
            f'<text x="{bx+32}" y="{by+28.5}" font-size="13" font-weight="600" class="sub">{escape(cat)}</text>'
        )
        px, py = bx + 18, by + 44
        max_x = bx + bw - 18
        for name, color in items:
            pw = round(38 + len(name) * 7.1)
            if px + pw > max_x:
                px = bx + 18
                py += 42
            icon_svg = STACK_ICONS.get(name, f'<circle cx="128" cy="128" r="80" fill="{color}"/>')
            out.append(
                f'<g style="animation:looppop 9s ease {.2+item_idx*.05:.2f}s infinite both">'
                f'<rect x="{px}" y="{py}" width="{pw}" height="34" rx="11" fill="{t["bg"]}" stroke="{t["border"]}"/>'
                f'<g style="animation:bob 3.6s ease-in-out {item_idx*.18:.2f}s infinite">'
                f'<svg x="{px+6}" y="{py+6}" width="22" height="22" viewBox="0 0 256 256" fill="none">{icon_svg}</svg></g>'
                f'<text x="{px+34}" y="{py+21.2}" font-size="12" font-weight="500">{escape(name)}</text></g>'
            )
            px += pw + 8
            item_idx += 1
        out.append("</g>")
    return wrap(W, h, "", f"<defs>{''.join(defs)}</defs>" + "\n".join(out), t)


def card_about(d: dict, t: dict) -> str:
    h = 342
    mono = "'SF Mono', 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace"
    kw = t["accent"]
    st = t["green"]
    tp = t["orange"]
    nm = t["text"]
    lines = [
        [(kw, "from "), (nm, "dataclasses "), (kw, "import "), (nm, "dataclass, field")],
        [(tp, "@dataclass")],
        [(kw, "class "), (tp, "Developer"), (nm, ":")],
        [(nm, "    name: "), (tp, "str "), (nm, "= "), (st, f'"{NAME}"')],
        [(nm, "    role: "), (tp, "str "), (nm, "= "), (st, '"B.Tech CSE student"')],
        [(nm, "    languages: "), (tp, "list "), (nm, "= ["), (st, '"Python"'), (nm, ", "), (st, '"TypeScript"'), (nm, ", "), (st, '"C#"'), (nm, "]")],
        [(nm, "    focus: "), (tp, "list "), (nm, "= ["), (st, '"Security"'), (nm, ", "), (st, '"AI/ML"'), (nm, ", "), (st, '"VR"'), (nm, "]")],
        [(kw, "    def "), (tp, "mindset"), (nm, "(self) -> "), (tp, "str"), (nm, ": "), (kw, "return "), (st, '"Build. Break. Learn. Repeat."')],
    ]
    out = [
        '<defs><clipPath id="ac"><rect x=".5" y=".5" width="839" height="341" rx="22"/></clipPath></defs>',
        '<g clip-path="url(#ac)">',
        f'<rect x="0" y="0" width="{W}" height="44" fill="{t["tile"]}"/>',
        f'<line x1="0" x2="{W}" y1="44" y2="44" stroke="{t["border"]}"/>',
        f'<circle cx="26" cy="22" r="6" fill="#ff2d20" style="animation:twinkle 3.2s ease-in-out infinite"/>',
        f'<circle cx="46" cy="22" r="6" fill="#f5a623" style="animation:twinkle 3.2s ease-in-out .4s infinite"/>',
        f'<circle cx="66" cy="22" r="6" fill="#9e141c" style="animation:twinkle 3.2s ease-in-out .8s infinite"/>',
        f'<text x="{W//2}" y="26" font-size="12.5" font-weight="500" text-anchor="middle" class="sub" style="font-family:{mono}">developer.py  —  {escape(USERNAME)}</text>',
        f'<circle cx="{W-116}" cy="22" r="4" fill="{t["green"]}" style="transform-box:fill-box;transform-origin:center;animation:pulse 2.2s ease-in-out infinite"/>',
        f'<text x="{W-104}" y="26" font-size="11.5" font-weight="500" class="sub">Python 3.12</text>',
        f'<rect x="0" y="44" width="{W}" height="24" fill="{t["accent"]}" style="animation:scanline 7s linear infinite"/>',
        '</g>',
    ]
    for i, segs in enumerate(lines):
        y = 78 + i * 26
        spans = "".join(f'<tspan fill="{col}">{escape(txt)}</tspan>' for col, txt in segs)
        out.append(
            f'<g style="animation:looppop 10s ease {.15+i*.12:.2f}s infinite both">'
            f'<text x="26" y="{y}" font-size="11.5" class="sub" style="font-family:{mono};opacity:.55">{i+1:02d}</text>'
            f'<text x="56" y="{y}" font-size="13" style="font-family:{mono}">{spans}</text></g>'
        )
    out.append(
        f'<g style="animation:looppop 10s ease 1.15s infinite both">'
        f'<rect x="24" y="280" width="{W-48}" height="42" rx="12" fill="{t["tile"]}" stroke="{t["border"]}"/>'
        f'<text x="42" y="305" font-size="12.5" style="font-family:{mono}">'
        f'<tspan fill="{t["accent"]}">❯ </tspan>'
        f'<tspan class="sub">python developer.py  →  </tspan>'
        f'<tspan fill="{t["green"]}" font-weight="600">"Build. Break. Learn. Repeat."</tspan></text>'
        f'<rect x="520" y="294" width="7" height="14" rx="1.5" fill="{t["accent"]}" style="animation:twinkle .95s steps(2) infinite"/></g>'
    )
    return wrap(W, h, "", "\n".join(out), t)


def card_projects(d: dict, t: dict) -> str:
    projects = [
        ("HashForge", "Security · npm Package", "Zero-dependency pure-JS Argon2id hashing (RFC 9106)", ["JavaScript", "RFC 9106", "npm"], t["accent"]),
        ("DrillVR", "AI · VR Simulation", "AI-driven live VR training drills built in Unity", ["Unity", "C#", "AI", "Netlify"], t["green"]),
        ("Apex Intelligence", "Quant · AI Backend", "Trading intelligence API with RAG, sentiment & GPT", ["Python", "FastAPI", "RAG"], t["orange"]),
        ("CBRN-Trainer", "Mobile VR · Sim", "Disaster response VR prototype for MHA PS-269", ["Unity", "C#", "VR"], "#b71c1c"),
    ]
    bw, bh, gap = 380, 128, 16
    h = 92 + 2 * bh + gap + 24
    defs, out = [], [heading("Featured projects", "Highlighted builds · click repository links below to explore")]
    for i, (name, kind, desc, tags, col) in enumerate(projects):
        r, c = divmod(i, 2)
        bx, by = PAD + c * (bw + gap), 92 + r * (bh + gap)
        defs.append(f'<clipPath id="pc{i}"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="16"/></clipPath>')
        out.append(
            f'<g style="animation:looppop 10s ease {.15+i*.12:.2f}s infinite both">'
            f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="16" fill="{t["tile"]}"/>'
            f'<g clip-path="url(#pc{i})"><rect x="{bx}" y="{by}" width="64" height="{bh}" fill="{col}" opacity=".14" '
            f'style="animation:sweep 6.5s ease-in-out {1.0+i*.45:.2f}s infinite"/>'
            f'<rect x="{bx}" y="{by+bh-3}" width="{bw}" height="3" fill="{col}" opacity=".55" '
            f'style="transform-box:fill-box;transform-origin:0 50%;animation:loopgrowx 10s cubic-bezier(.2,.8,.2,1) {.25+i*.1:.2f}s infinite both"/></g>'
            f'<circle cx="{bx+20}" cy="{by+24}" r="4.5" fill="{col}" style="transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-in-out {i*.3:.2f}s infinite"/>'
            f'<text x="{bx+33}" y="{by+29}" font-size="15.5" font-weight="600" style="fill:{t["accent"]}">{escape(name)}</text>'
            f'<text x="{bx+bw-18}" y="{by+28}" font-size="11" font-weight="500" text-anchor="end" class="sub">{escape(kind)}</text>'
            f'<text x="{bx+18}" y="{by+54}" font-size="12" class="sub">{escape(short(desc, 54))}</text>'
        )
        px = bx + 18
        for tag in tags:
            tw = round(16 + len(tag) * 6.5)
            out.append(
                f'<rect x="{px}" y="{by+78}" width="{tw}" height="24" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>'
                f'<text x="{px+tw/2:.1f}" y="{by+93.5}" font-size="11" font-weight="500" text-anchor="middle">{escape(tag)}</text>'
            )
            px += tw + 7
        out.append("</g>")
    return wrap(W, h, "", f"<defs>{''.join(defs)}</defs>" + "\n".join(out), t)


def card_mission(d: dict, t: dict) -> str:
    goals = [
        ("Security & Cryptography", "Expanding HashForge & zero-dep tools", "Shipping", t["accent"]),
        ("AI & Quant Engineering", "Scaling RAG, agents & ML backends", "Active", t["green"]),
        ("VR & Interactive 3D", "Iterating on DrillVR & CBRN sims", "Building", t["orange"]),
        ("Full-Stack Craft", "Shipping polished web apps & APIs", "Active", t["accent"]),
        ("Open Source", "Contributing & publishing packages", "Growing", t["green"]),
        ("Engineering Depth", "Mastering C++, systems & algorithms", "2027 Goal", "#d91e2b"),
    ]
    bw, bh, gap = 380, 74, 14
    h = 92 + 3 * bh + 2 * gap + 24
    defs, out = [], [heading("Current mission", "2026–2027 engineering roadmap & focus areas")]
    for i, (title, sub, badge, col) in enumerate(goals):
        r, c = divmod(i, 2)
        bx, by = PAD + c * (bw + gap), 92 + r * (bh + gap)
        defs.append(f'<clipPath id="mc{i}"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="15"/></clipPath>')
        bw_badge = round(18 + len(badge) * 6.4)
        out.append(
            f'<g style="animation:looppop 10s ease {.15+i*.1:.2f}s infinite both">'
            f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="15" fill="{t["tile"]}"/>'
            f'<g clip-path="url(#mc{i})"><rect x="{bx}" y="{by}" width="54" height="{bh}" fill="{col}" opacity=".12" '
            f'style="animation:sweep 7s ease-in-out {1.1+i*.4:.2f}s infinite"/></g>'
            f'<circle cx="{bx+26}" cy="{by+bh/2}" r="11" fill="none" stroke="{col}" stroke-width="1.5" stroke-dasharray="4 3" '
            f'style="transform-box:fill-box;transform-origin:center;animation:spin 9s linear infinite"/>'
            f'<circle cx="{bx+26}" cy="{by+bh/2}" r="4" fill="{col}" '
            f'style="transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-in-out {i*.3:.2f}s infinite"/>'
            f'<text x="{bx+48}" y="{by+30}" font-size="13.5" font-weight="600">{escape(title)}</text>'
            f'<text x="{bx+48}" y="{by+50}" font-size="11.5" class="sub">{escape(sub)}</text>'
            f'<rect x="{bx+bw-bw_badge-14}" y="{by+25}" width="{bw_badge}" height="22" rx="11" fill="{t["bg"]}" stroke="{t["border"]}"/>'
            f'<text x="{bx+bw-bw_badge/2-14:.1f}" y="{by+39.5}" font-size="10.5" font-weight="600" text-anchor="middle" style="fill:{col}">{escape(badge)}</text></g>'
        )
    return wrap(W, h, "", f"<defs>{''.join(defs)}</defs>" + "\n".join(out), t)


def card_divider(d: dict, t: dict) -> str:
    h = 20
    body = f"""
<defs>
  <linearGradient id="dg" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{t['accent']}" stop-opacity="0"/>
    <stop offset=".5" stop-color="{t['accent']}" stop-opacity=".95"/>
    <stop offset="1" stop-color="{t['green']}" stop-opacity="0"/>
  </linearGradient>
  <clipPath id="dc"><rect x="{PAD}" y="8" width="{W-2*PAD}" height="4" rx="2"/></clipPath>
</defs>
<rect x="{PAD}" y="9" width="{W-2*PAD}" height="2" rx="1" fill="{t['border']}" opacity=".55"/>
<g clip-path="url(#dc)">
  <rect x="0" y="8" width="140" height="4" rx="2" fill="url(#dg)" style="animation:glide 3.6s ease-in-out infinite"/>
</g>
<circle cx="{W//2}" cy="10" r="3.5" fill="{t['accent']}" style="transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-in-out infinite"/>
"""
    return wrap(W, h, "", body, t, card=False)


def card_highlights(d: dict, t: dict) -> str:
    items = [
        ("B.Tech CSE", "Newton School of Technology", t["accent"], "chip"),
        ("Published on npm", "hashforge · Argon2id RFC 9106", t["green"], "ring"),
        ("VR Simulation", "Unity · DrillVR & CBRN-Trainer", t["orange"], "orbit"),
        ("AI & Quant ML", "FastAPI, RAG & computer vision", t["accent"], "pipe"),
        ("Full-Stack Web", "React, Next.js, Node & Vite", t["green"], "arc"),
        ("23+ Public Repos", "Shipping real tools & demos", "#d91e2b", "eq"),
    ]
    tw, th, gap = 248, 88, 16
    h = 92 + 2 * th + gap + 24
    defs, out = [], [heading("Beyond the code", "Highlights, domains & engineering focus")]
    for i, (title, sub, col, kind) in enumerate(items):
        r, c = divmod(i, 3)
        x, y = PAD + c * (tw + gap), 92 + r * (th + gap)
        defs.append(f'<clipPath id="hc{i}"><rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="16"/></clipPath>')
        ix, iy = x + 26, y + 32
        if kind == "eq":
            glyph = "".join(
                f'<rect x="{ix-10+k*5}" y="{iy-8}" width="3" height="16" rx="1.5" fill="{col}" '
                f'style="transform-box:fill-box;transform-origin:50% 100%;animation:barsway {.8+(k%3)*.2:.2f}s ease-in-out {k*.1:.2f}s infinite"/>'
                for k in range(4)
            )
        elif kind == "arc":
            glyph = (
                f'<path d="M{ix-10},{iy+6} Q{ix},{iy-12} {ix+10},{iy+6}" fill="none" stroke="{col}" stroke-width="2" stroke-linecap="round" '
                f'pathLength="1" stroke-dasharray="1" style="animation:loopdraw 4s ease infinite"/>'
                f'<circle cx="{ix+10}" cy="{iy+6}" r="3" fill="{col}" style="transform-box:fill-box;transform-origin:center;animation:pulse 1.8s ease-in-out infinite"/>'
            )
        elif kind == "orbit":
            glyph = (
                f'<circle cx="{ix}" cy="{iy}" r="11" fill="none" stroke="{col}" stroke-width="1.5" stroke-dasharray="5 3" '
                f'style="transform-box:fill-box;transform-origin:center;animation:spin 6s linear infinite"/>'
                f'<circle cx="{ix}" cy="{iy}" r="3.5" fill="{col}" style="transform-box:fill-box;transform-origin:center;animation:pulse 2.2s ease-in-out infinite"/>'
            )
        elif kind == "pipe":
            glyph = (
                f'<line x1="{ix-10}" y1="{iy}" x2="{ix+10}" y2="{iy}" stroke="{col}" stroke-width="2" stroke-dasharray="3 2"/>'
                f'<circle cx="{ix-10}" cy="{iy}" r="3" fill="{col}" style="transform-box:fill-box;transform-origin:center;animation:pulse 2s ease-in-out infinite"/>'
                f'<circle cx="{ix+10}" cy="{iy}" r="3" fill="{col}" style="transform-box:fill-box;transform-origin:center;animation:pulse 2s ease-in-out .6s infinite"/>'
            )
        elif kind == "ring":
            glyph = (
                f'<circle cx="{ix}" cy="{iy}" r="10" fill="none" stroke="{col}" stroke-width="2" pathLength="1" stroke-dasharray="1" '
                f'style="animation:loopdraw 5s ease infinite"/>'
                f'<text x="{ix}" y="{iy+3.5}" font-size="9" font-weight="700" text-anchor="middle" style="fill:{col}">{{}}</text>'
            )
        else:
            glyph = (
                f'<rect x="{ix-9}" y="{iy-9}" width="18" height="18" rx="4" fill="none" stroke="{col}" stroke-width="1.8"/>'
                f'<circle cx="{ix}" cy="{iy}" r="4" fill="{col}" style="transform-box:fill-box;transform-origin:center;animation:pulse 2.2s ease-in-out infinite"/>'
            )
        out.append(
            f'<g style="animation:looppop 10s ease {.12+i*.09:.2f}s infinite both">'
            f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="16" fill="{t["tile"]}"/>'
            f'<g clip-path="url(#hc{i})"><rect x="{x}" y="{y}" width="52" height="{th}" fill="{col}" opacity=".13" '
            f'style="animation:sweep 6.5s ease-in-out {1.0+i*.4:.2f}s infinite"/></g>'
            f'<rect x="{x+12}" y="{y+18}" width="28" height="28" rx="9" fill="{t["bg"]}" stroke="{t["border"]}"/>'
            f'{glyph}'
            f'<text x="{x+50}" y="{y+31}" font-size="14" font-weight="600">{escape(title)}</text>'
            f'<text x="{x+16}" y="{y+66}" font-size="11.5" class="sub">{escape(sub)}</text></g>'
        )
    return wrap(W, h, "", f"<defs>{''.join(defs)}</defs>" + "\n".join(out), t)


def card_learning(d: dict, t: dict) -> str:
    rows = [
        ("Applied Cryptography", "RFC standards, hashing & secure auth", 86, t["accent"]),
        ("AI & LLM Engineering", "RAG pipelines, FastAPI & model eval", 84, t["green"]),
        ("VR & 3D Systems", "Unity C#, simulation & spatial UX", 80, t["orange"]),
        ("Full-Stack Architecture", "TypeScript, Next.js, Node & APIs", 88, t["accent"]),
        ("Computer Vision", "OpenCV, EasyOCR & ViT (TrOCR)", 75, t["green"]),
        ("Systems & Algorithms", "C++, Python & problem solving", 78, "#d91e2b"),
    ]
    bw, bh, gap = 380, 68, 14
    h = 92 + 3 * bh + 2 * gap + 24
    defs, out = [], [heading("What I'm learning right now", "Active practice areas & engineering momentum")]
    for i, (title, sub, pct, col) in enumerate(rows):
        r, c = divmod(i, 2)
        bx, by = PAD + c * (bw + gap), 92 + r * (bh + gap)
        bar_w = bw - 36
        fill_w = round(bar_w * pct / 100)
        defs.append(f'<clipPath id="lc{i}"><rect x="{bx+18}" y="{by+48}" width="{fill_w}" height="6" rx="3"/></clipPath>')
        out.append(
            f'<g style="animation:looppop 10s ease {.12+i*.08:.2f}s infinite both">'
            f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="15" fill="{t["tile"]}"/>'
            f'<circle cx="{bx+22}" cy="{by+22}" r="4" fill="{col}" style="transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-in-out {i*.25:.2f}s infinite"/>'
            f'<text x="{bx+34}" y="{by+26}" font-size="13" font-weight="600">{escape(title)}</text>'
            f'<text x="{bx+bw-18}" y="{by+26}" font-size="11.5" font-weight="600" text-anchor="end" style="fill:{col}">{pct}%</text>'
            f'<text x="{bx+18}" y="{by+41}" font-size="11" class="sub">{escape(sub)}</text>'
            f'<rect x="{bx+18}" y="{by+48}" width="{bar_w}" height="6" rx="3" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width=".6"/>'
            f'<rect x="{bx+18}" y="{by+48}" width="{fill_w}" height="6" rx="3" fill="{col}" '
            f'style="transform-box:fill-box;transform-origin:0 50%;animation:loopgrowx 10s cubic-bezier(.2,.8,.2,1) {.25+i*.08:.2f}s infinite both"/>'
            f'<g clip-path="url(#lc{i})"><rect x="{bx+18}" y="{by+48}" width="44" height="6" fill="#ffffff" opacity=".45" '
            f'style="animation:sweep 4.5s ease-in-out {1.0+i*.35:.2f}s infinite"/></g></g>'
        )
    return wrap(W, h, "", f"<defs>{''.join(defs)}</defs>" + "\n".join(out), t)


def card_footer(d: dict, t: dict) -> str:
    h = 110
    quote = "The best way to learn is to build something, break it, and understand why."
    w1 = f"M0,84 Q105,64 210,84 T420,84 T630,84 T840,84 T1050,84 T1260,84 L1260,{h} L0,{h} Z"
    w2 = f"M0,90 Q105,102 210,90 T420,90 T630,90 T840,90 T1050,90 T1260,90 L1260,{h} L0,{h} Z"
    pulse_line = (
        f"M32,20 L310,20 L330,10 L345,30 L360,14 L375,20 L465,20 L480,10 L495,30 L510,14 L525,20 L{W-32},20"
    )
    eq = "".join(
        f'<rect x="{34+i*7}" y="40" width="3.5" height="20" rx="1.75" fill="{col}" opacity=".78" '
        f'style="transform-box:fill-box;transform-origin:50% 100%;animation:barsway {1.1+(i%3)*.25:.2f}s ease-in-out {i*.12:.2f}s infinite"/>'
        for i, col in enumerate((t["accent"], t["green"], t["orange"], t["accent"], t["green"]))
    )
    eq_r = "".join(
        f'<rect x="{W-68+i*7}" y="40" width="3.5" height="20" rx="1.75" fill="{col}" opacity=".78" '
        f'style="transform-box:fill-box;transform-origin:50% 100%;animation:barsway {1.1+((4-i)%3)*.25:.2f}s ease-in-out {i*.14:.2f}s infinite"/>'
        for i, col in enumerate((t["green"], t["accent"], t["orange"], t["green"], t["accent"]))
    )
    css = """
  .fw1 { animation: slidewave 8s linear infinite; }
  .fw2 { animation: slidewave 12s linear infinite reverse; }
"""
    body = f"""
<defs><clipPath id="fc"><rect width="{W}" height="{h}" rx="22"/></clipPath></defs>
<g clip-path="url(#fc)">
  <path class="fw1" d="{w1}" fill="{t['accent']}" opacity=".12"/>
  <path class="fw2" d="{w2}" fill="{t['green']}" opacity=".11"/>
  <path d="{pulse_line}" fill="none" stroke="{t['accent']}" stroke-width="1.3" opacity=".35" pathLength="1" stroke-dasharray="1" style="animation:loopdraw 7s ease infinite"/>
  {eq}
  {eq_r}
</g>
<text x="{W//2}" y="53" font-size="13.5" font-style="italic" font-weight="500" text-anchor="middle" class="sub fade">{escape(quote)}</text>
<text x="{W//2}" y="76" font-size="11.5" font-weight="500" text-anchor="middle" style="fill:{t['accent']};animation:twinkle 3.5s ease-in-out infinite">@{escape(USERNAME)}  ·  Build · Break · Learn · Repeat</text>
"""
    return wrap(W, h, css, body, t)


CARDS = {
    "banner": card_banner,
    "about": card_about,
    "highlights": card_highlights,
    "stack": card_stack,
    "learning": card_learning,
    "overview": card_overview,
    "heatmap": card_heatmap,
    "monthly": card_monthly,
    "languages": card_languages,
    "repos": card_repos,
    "projects": card_projects,
    "mission": card_mission,
    "divider": card_divider,
    "footer": card_footer,
}


# --------------------------------------------------------------------------- #
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--demo", action="store_true", help="use sample data (no token needed)")
    ap.add_argument("--data", type=Path, help="load pre-fetched stats JSON instead of calling API")
    ap.add_argument("--out", type=Path, default=OUT_DIR, help="output directory")
    args = ap.parse_args()

    if args.data:
        data = json.loads(args.data.read_text(encoding="utf-8"))
    elif args.demo:
        data = fake_data()
    else:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if not token:
            print("Set GITHUB_TOKEN (or use --demo / --data).", file=sys.stderr)
            return 1
        data = fetch_live(token)

    args.out.mkdir(parents=True, exist_ok=True)
    for old_svg in args.out.glob("*.svg"):
        if not old_svg.name.startswith("ironman-"):
            old_svg.unlink()
    for theme_name, theme in THEMES.items():
        for card_name, fn in CARDS.items():
            path = args.out / f"ironman-{card_name}-{theme_name}.svg"
            path.write_text(fn(data, theme), encoding="utf-8")
    print(f"Wrote {len(CARDS) * len(THEMES)} SVGs to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
