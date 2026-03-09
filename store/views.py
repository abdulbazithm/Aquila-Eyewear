from django.shortcuts import render, get_object_or_404, redirect
from .models import Product, Address, Cart, CartItem, Order, OrderItem
from .forms import RegisterForm, ProfileForm, AddressForm
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from reportlab.pdfgen import canvas

def register(request):

    if request.method == "POST":
        form = RegisterForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')

    else:
        form = RegisterForm()

    return render(request, 'register.html', {'form': form})


def user_login(request):
    return render(request, 'login.html')


def user_logout(request):
    logout(request)
    return redirect('home')




@login_required
def profile(request):

    profile = request.user.profile
    addresses = Address.objects.filter(user=request.user)

    if request.method == "POST":
        form = ProfileForm(request.POST, instance=profile)

        if form.is_valid():
            form.save()
            return redirect('profile')

    else:
        form = ProfileForm(instance=profile)

    return render(request, 'profile.html', {
        'form': form,
        'addresses': addresses
    })


@login_required
def add_address(request):

    if request.method == "POST":
        form = AddressForm(request.POST)

        if form.is_valid():
            address = form.save(commit=False)
            address.user = request.user
            address.save()

            return redirect('profile')

    else:
        form = AddressForm()

    return render(request, 'address_form.html', {'form': form})



@login_required
def edit_address(request, id):

    address = get_object_or_404(Address, id=id, user=request.user)

    if request.method == "POST":
        form = AddressForm(request.POST, instance=address)

        if form.is_valid():
            form.save()
            return redirect('profile')

    else:
        form = AddressForm(instance=address)

    return render(request, 'address_form.html', {'form': form})



@login_required
def delete_address(request, id):

    address = get_object_or_404(Address, id=id, user=request.user)

    address.delete()

    return redirect('profile')


def home(request):
    products = Product.objects.all()
    return render(request, 'home.html', {'products': products})


def product_detail(request, id):
    product = get_object_or_404(Product, id=id)
    return render(request, 'product_detail.html', {'product': product})




@login_required
def add_to_cart(request, product_id):

    product = get_object_or_404(Product, id=product_id)

    cart, created = Cart.objects.get_or_create(user=request.user)

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product
    )

    if not created:
        cart_item.quantity += 1
        cart_item.save()

    return redirect('cart')


@login_required
def cart(request):

    cart, created = Cart.objects.get_or_create(user=request.user)

    items = CartItem.objects.filter(cart=cart)

    total = sum(item.subtotal() for item in items)

    return render(request, 'cart.html', {
        'items': items,
        'total': total
    })



@login_required
def update_cart(request, item_id):

    item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)

    quantity = int(request.POST.get('quantity'))

    if quantity > 0:
        item.quantity = quantity
        item.save()

    return redirect('cart')



@login_required
def remove_cart(request, item_id):

    item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)

    item.delete()

    return redirect('cart')



@login_required
def checkout(request):

    cart = Cart.objects.get(user=request.user)
    items = CartItem.objects.filter(cart=cart)

    addresses = Address.objects.filter(user=request.user)

    total = sum(item.subtotal() for item in items)

    return render(request, 'checkout.html', {
        'items': items,
        'addresses': addresses,
        'total': total
    })


@login_required
def place_order(request):

    cart = Cart.objects.get(user=request.user)
    items = CartItem.objects.filter(cart=cart)

    address_id = request.POST.get('address')

    address = Address.objects.get(id=address_id)

    total = sum(item.subtotal() for item in items)

    order = Order.objects.create(
        user=request.user,
        address=address,
        total_amount=total
    )

    for item in items:
        OrderItem.objects.create(
            order=order,
            product=item.product,
            quantity=item.quantity,
            price=item.product.price
        )

    items.delete()

    return redirect('order_success')


@login_required
def order_success(request):
    return render(request, 'order_success.html')



@login_required
def my_orders(request):

    orders = Order.objects.filter(user=request.user).order_by('-created_at')

    return render(request, 'my_orders.html', {
        'orders': orders
    })

@login_required
def order_detail(request, order_id):

    order = get_object_or_404(Order, id=order_id, user=request.user)

    items = OrderItem.objects.filter(order=order)

    return render(request, 'order_detail.html', {
        'order': order,
        'items': items
    })



def download_invoice(request, order_id):

    order = Order.objects.get(id=order_id, user=request.user)
    items = OrderItem.objects.filter(order=order)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{order.id}.pdf"'

    p = canvas.Canvas(response)

    y = 800

    p.drawString(100, y, f"Invoice - Order #{order.id}")
    y -= 40

    p.drawString(100, y, f"Customer: {order.user.username}")
    y -= 20

    p.drawString(100, y, f"Phone: {order.address.phone}")
    y -= 20

    p.drawString(100, y, f"Address: {order.address.address_line}")
    y -= 20

    p.drawString(100, y, f"{order.address.city}, {order.address.state}")
    y -= 40

    p.drawString(100, y, "Items")
    y -= 20

    for item in items:

        p.drawString(
            100,
            y,
            f"{item.product.name} | Qty: {item.quantity} | ₹{item.subtotal()}"
        )

        y -= 20

    y -= 20

    p.drawString(100, y, f"Total: ₹{order.total_amount}")

    p.showPage()
    p.save()

    return response