from flask import Flask
app=Flask(__name__)
@app.route("/")
def greet():
	return "Hello world...this is v2!"
app.run("0.0.0.0",port=5500)
