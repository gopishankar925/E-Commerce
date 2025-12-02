from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from .models import Category, Product, Order, OrderItem, UserAccount
from functools import wraps
from django.contrib.admin.views.decorators import staff_member_required

# -------------------- Custom Login Decorator --------------------
def login_required_custom(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.session.get('user_id'):
            messages.warning(request, "Please login first.")
            return redirect('user_login')
        return view_func(request, *args, **kwargs)
    return wrapper


# -------------------- Home & Listing Views --------------------

def index(request):
    return render(request, 'home/index.html')


def category_list(request):
    categories = Category.objects.all()
    return render(request, 'home/category.html', {'categories': categories})


# -------------------- Products --------------------
def product_list(request, category_id=None):
    categories = Category.objects.all()  # Needed to show category list

    search_query = request.GET.get('search', '')

    if category_id:
        selected_category = get_object_or_404(Category, id=category_id)
        products = Product.objects.filter(category=selected_category)
    else:
        selected_category = None
        products = Product.objects.all()

    if search_query:
        products = products.filter(name__icontains=search_query)

    context = {
        'products': products,
        'categories': categories,
        'selected_category': selected_category,
        'search': search_query
    }
    return render(request, 'home/product.html', context)

# -------------------- Orders Page --------------------

@login_required_custom
def order_list(request):
    """Display all orders for the logged-in user"""
    user_email = request.session.get('user_email')
    orders = Order.objects.filter(customer_email=user_email).prefetch_related('items')

    for order in orders:
        order.total = sum(item.subtotal() for item in order.items.all())

    return render(request, 'home/order_list.html', {'orders': orders})


# -------------------- Single Product Order --------------------

@login_required_custom
def order_item(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    if request.method == 'POST':
        customer_name = request.session.get('user_name')
        customer_email = request.session.get('user_email')
        customer_phone = request.POST['customer_phone']
        quantity = int(request.POST.get('quantity', 1))
        address = request.POST['address']

        order = Order.objects.create(
            customer_name=customer_name,
            customer_email=customer_email,
            customer_phone=customer_phone,
            address=address
        )

        OrderItem.objects.create(
            order=order,
            product=product,
            quantity=quantity,
            price=product.price
        )

        return render(request, 'home/checkout_success.html', {'order': order})

    return render(request, 'home/order_item.html', {'product': product})

def order_details(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    # Calculate total dynamically
    total = sum(item.product.price * item.quantity for item in order.items.all())

    return render(request, 'home/order_details.html', {
        'order': order,
        'total': total
    })


# -------------------- Cart Utilities --------------------

def _get_cart(request):
    return request.session.get('cart', {})


def _save_cart(request, cart):
    request.session['cart'] = cart
    request.session.modified = True


# -------------------- Cart Actions --------------------

def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    qty = int(request.POST.get('quantity', 1)) if request.method == 'POST' else int(request.GET.get('quantity', 1))
    cart = _get_cart(request)
    pid = str(product_id)
    cart[pid] = cart.get(pid, 0) + qty
    _save_cart(request, cart)
    return redirect(request.META.get('HTTP_REFERER', reverse('product_list')))


def view_cart(request):
    cart = _get_cart(request)
    product_ids = [int(pid) for pid in cart.keys()] if cart else []
    products = Product.objects.filter(id__in=product_ids)

    cart_items = []
    total = 0
    for p in products:
        qty = cart.get(str(p.id), 0)
        subtotal = p.price * qty
        total += subtotal
        cart_items.append({'product': p, 'quantity': qty, 'subtotal': subtotal})

    return render(request, 'home/cart.html', {'cart_items': cart_items, 'cart_total': total})


def update_cart(request, product_id):
    if request.method == 'POST':
        qty = int(request.POST.get('quantity', 1))
        cart = _get_cart(request)
        pid = str(product_id)
        if qty > 0:
            cart[pid] = qty
        else:
            cart.pop(pid, None)
        _save_cart(request, cart)
    return redirect('view_cart')


def remove_from_cart(request, product_id):
    cart = _get_cart(request)
    pid = str(product_id)
    if pid in cart:
        cart.pop(pid)
        _save_cart(request, cart)
    return redirect('view_cart')


def clear_cart(request):
    request.session['cart'] = {}
    request.session.modified = True
    return redirect('view_cart')


# -------------------- Checkout --------------------

@login_required_custom
def checkout(request):
    cart = _get_cart(request)
    if not cart:
        return redirect('view_cart')

    products = Product.objects.filter(id__in=[int(pid) for pid in cart.keys()])

    if request.method == 'POST':
        customer_name = request.session.get('user_name')
        customer_email = request.session.get('user_email')
        customer_phone = request.POST['customer_phone']
        address = request.POST['address']

        order = Order.objects.create(
            customer_name=customer_name,
            customer_email=customer_email,
            customer_phone=customer_phone,
            address=address
        )

        for product in products:
            qty = cart[str(product.id)]
            OrderItem.objects.create(order=order, product=product, quantity=qty, price=product.price)

        clear_cart(request)
        return render(request, 'home/checkout_success.html', {'order': order})

    cart_items = []
    total = 0
    for product in products:
        qty = cart[str(product.id)]
        subtotal = product.price * qty
        total += subtotal
        cart_items.append({'product': product, 'quantity': qty, 'subtotal': subtotal})

    return render(request, 'home/checkout.html', {'cart_items': cart_items, 'cart_total': total})


# -------------------- User Authentication --------------------

def user_signup(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']
        confirm_password = request.POST['confirm_password']

        if password != confirm_password:
            messages.error(request, 'Passwords do not match!')
            return redirect('user_signup')

        if UserAccount.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists!')
            return redirect('user_signup')

        UserAccount.objects.create(username=username, email=email, password=password)
        messages.success(request, 'Signup successful! Please login.')
        return redirect('user_login')

    return render(request, 'home/user_signup.html')


def user_login(request):
    if request.method == 'POST':
        email = request.POST['email']
        password = request.POST['password']

        try:
            user = UserAccount.objects.get(email=email, password=password)
            request.session['user_id'] = user.id
            request.session['user_name'] = user.username
            request.session['user_email'] = user.email
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('index')  # ✅ Redirect to Home page instead of Orders
        except UserAccount.DoesNotExist:
            messages.error(request, 'Invalid credentials!')
            return redirect('user_login')

    return render(request, 'home/user_login.html')


def user_logout(request):
    request.session.flush()
    messages.success(request, 'Logged out successfully!')
    return redirect('index')  # ✅ Redirect to Home page after logout


@login_required_custom
def user_orders(request):
    """Display all orders for the logged-in user"""
    user_email = request.session.get('user_email')
    orders = Order.objects.filter(customer_email=user_email).prefetch_related('items')

    for order in orders:
        order.total = sum(item.subtotal() for item in order.items.all())

    return render(request, 'home/user_orders.html', {'orders': orders})


def admin_login(request):
    if request.method == 'POST':
        email = request.POST['email']
        password = request.POST['password']

        if email == "admin@gmail.com" and password == "admin123":
            request.session['admin'] = True
            messages.success(request, "Admin Login Successful")
            return redirect('admin_dashboard')
        else:
            messages.error(request, "Invalid Admin Credentials")
            return redirect('admin_login')

    return render(request, 'home/admin_login.html')


def admin_dashboard(request):
    if not request.session.get('admin'):
        return redirect('admin_login')

    orders = Order.objects.all().order_by('-order_date')
    users = UserAccount.objects.all()
    products = Product.objects.all()
    categories = Category.objects.all()

    return render(request, 'home/admin_dashboard.html', {
        'orders': orders,
        'users': users,
        'products': products,
        'categories': categories
    })

@login_required_custom
def add_product(request):
    if request.method == "POST":
        name = request.POST["name"]
        category = Category.objects.get(id=request.POST["category"])
        price = request.POST["price"]
        description = request.POST["description"]
        image = request.FILES["image"]
        Product.objects.create(
            name=name, category=category, price=price, description=description, image=image
        )
        messages.success(request, "Product added successfully!")
        return redirect("admin_dashboard")
    categories = Category.objects.all()
    return render(request, "home/add_product.html", {"categories": categories})


@login_required_custom
def edit_product(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if request.method == "POST":
        product.name = request.POST["name"]
        product.category = Category.objects.get(id=request.POST["category"])
        product.price = request.POST["price"]
        product.description = request.POST["description"]
        if request.FILES.get("image"):
            product.image = request.FILES["image"]
        product.save()
        messages.success(request, "Product updated successfully!")
        return redirect("admin_dashboard")
    categories = Category.objects.all()
    return render(request, "home/edit_product.html", {"product": product, "categories": categories})


@login_required_custom
def delete_product(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    product.delete()
    messages.success(request, "Product deleted successfully!")
    return redirect("admin_dashboard")


@login_required_custom
def delete_user(request, user_id):
    user = get_object_or_404(UserAccount, id=user_id)
    user.delete()
    messages.success(request, "User deleted successfully!")
    return redirect("admin_dashboard")


@login_required_custom
def delete_order(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    order.delete()
    messages.success(request, "Order deleted successfully!")
    return redirect("admin_dashboard")




