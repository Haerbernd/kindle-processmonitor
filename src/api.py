#!/usr/bin/env python3

from flask import Flask

STATIC_HTML: str = 'static/'

app: Flask = Flask(__name__, static_folder=STATIC_HTML)

@app.route('/')
def index() -> str:
    return '<p>Hello World</p>'
