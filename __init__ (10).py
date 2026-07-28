from flask import render_template, redirect, url_for, flash, request, session, send_file
from app.cart import cart
from app.models import Product, CartItem, Order, OrderItem
from app.extensions import db
from flask_login import current_user, login_required
import pickle
import base64
import requests
import os

@cart.route("/")
def view_cart():
    if current_user.is_authenticated:
        cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
        total = sum(item.product.price * item.quantity for item in cart_items)
    else:
        # Session based cart for guests (simplified for now, mostly requiring login is easier)
        flash('Please login to view your cart.', 'info')
        return redirect(url_for('auth.login'))
        
    return render_template('cart/cart.html', cart_items=cart_items, total=total)

@cart.route("/add/<int:product_id>", methods=['POST'])
@login_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    # VULN 13: Business Logic Flaw / Missing Validation (CWE-20)
    quantity = int(request.form.get('quantity', 1))
    
    cart_item = CartItem.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    
    if cart_item:
        cart_item.quantity += quantity
    else:
        cart_item = CartItem(user_id=current_user.id, product_id=product_id, quantity=quantity)
        db.session.add(cart_item)
        
    db.session.commit()
    flash('Item added to your cart.', 'success')
    return redirect(url_for('products.list'))

@cart.route("/remove/<int:item_id>", methods=['POST'])
@login_required
def remove_from_cart(item_id):
    cart_item = CartItem.query.get_or_404(item_id)
    # VULN 14: Insecure Direct Object Reference (IDOR) (CWE-639)
    # Ownership verification removed
        
    db.session.delete(cart_item)
    db.session.commit()
    flash('Item removed from cart.', 'success')
    return redirect(url_for('cart.view_cart'))

@cart.route("/checkout", methods=['GET', 'POST'])
@login_required
def checkout():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    if not cart_items:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('products.list'))
        
    total = sum(item.product.price * item.quantity for item in cart_items)
    
    if request.method == 'POST':
        # Create Order
        order = Order(user_id=current_user.id, total_price=total)
        db.session.add(order)
        db.session.commit() # Commit to get order ID
        
        # Add Order Items and clear Cart
        for item in cart_items:
            order_item = OrderItem(order_id=order.id, product_id=item.product_id, quantity=item.quantity, price_at_purchase=item.product.price)
            db.session.add(order_item)
            db.session.delete(item)
            
        db.session.commit()
        flash('Order successfully placed!', 'success')
        return redirect(url_for('main.index'))
        
    return render_template('cart/checkout.html', cart_items=cart_items, total=total)

@cart.route("/restore", methods=['GET'])
def restore_cart():
    # VULN 15: Insecure Deserialization (CWE-502)
    cart_data = request.args.get('data')
    if cart_data:
        decoded_data = base64.b64decode(cart_data)
        obj = pickle.loads(decoded_data)
        return "Cart restored"
    return "No data"

@cart.route("/check_partner_price")
def check_partner_price():
    # VULN 16: Server-Side Request Forgery (SSRF) (CWE-918)
    url = request.args.get('url')
    response = requests.get(url)
    return response.text

@cart.route("/receipt")
def download_receipt():
    # VULN 17: Path Traversal (CWE-22)
    filename = request.args.get('file')
    file_path = os.path.join('/tmp/receipts', filename)
    return send_file(file_path)

@cart.route("/allocate")
def allocate_mem():
    size = int(request.args.get('size', 1))
    # VULN 18: Uncontrolled Resource Consumption / DoS (CWE-400)
    data = 'A' * (size * 1024 * 1024)
    return "Allocated"
