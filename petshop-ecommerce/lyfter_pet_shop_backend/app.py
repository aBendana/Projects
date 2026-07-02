from flask import Flask
from flask_cors import CORS
from app.routes.api_login import logins_bp
from app.routes.api_admin_users import admin_users_bp
from app.routes.api_products import products_bp
from app.routes.api_client_info import client_info_bp
from app.routes.api_cart import cart_bp
from app.routes.api_invoice import invoice_bp


app = Flask(__name__)
CORS(app, origins=["http://localhost:8000", "http://127.0.0.1:8000", "http://localhost:5500", "http://127.0.0.1:5500"])

#  registering the blueprints
#app.register_blueprint(name_bp, url_prefix='/*/**')
app.register_blueprint(logins_bp)
app.register_blueprint(admin_users_bp)
app.register_blueprint(products_bp)
app.register_blueprint(client_info_bp)
app.register_blueprint(cart_bp)
app.register_blueprint(invoice_bp)


@app.route("/")
def root():
    return "<h1>Welcome to Lyfter Ecommerce Pet Shop!</h1>"


if __name__ == '__main__':
    app.run(debug=True)
