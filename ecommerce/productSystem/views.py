from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout, views as auth_views
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import ProductForm
from .models import Product


def products_list(request):
    query = request.GET.get("q", "").strip()
    sort = request.GET.get("sort", "name")
    products = Product.objects.all()
    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query) | Q(color__icontains=query))
    sort_fields = {"name": "name", "price_asc": "price", "price_desc": "-price", "newest": "-pk"}
    if sort not in sort_fields:
        sort = "name"
    products = products.order_by(sort_fields[sort])
    cart_count = sum(request.session.get("cart", {}).values())
    if request.GET.get("q", "").strip():
        result_count = products.count()
        if result_count:
            messages.info(request, f"Showing {result_count} result(s) for ‘{query}’.")
        else:
            messages.info(request, f"No products matched ‘{query}’.")
    elif request.GET.get("sort"):
        messages.info(request, "Product order updated.")
    return render(request, "products.html", {"products": products, "cart_count": cart_count, "query": query, "sort": sort})


def register(request):
    if request.user.is_authenticated:
        messages.info(request, "You are already signed in.")
        return redirect("products_list")
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Your account is ready. Welcome to Everyday Goods!")
        return redirect("products_list")
    return render(request, "registration/register.html", {"form": form})


class ToastLoginView(auth_views.LoginView):
    template_name = "registration/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, f"Welcome back, {form.get_user().get_username()}.")
        return super().form_valid(form)

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            messages.info(request, "You are already signed in.")
        return super().dispatch(request, *args, **kwargs)


@require_POST
def logout_user(request):
    if request.user.is_authenticated:
        username = request.user.get_username()
        logout(request)
        messages.success(request, f"You have signed out, {username}.")
    else:
        messages.info(request, "You were already signed out.")
    return redirect("products_list")


def staff_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_staff:
            return view_func(request, *args, **kwargs)
        if request.user.is_authenticated:
            messages.error(request, "You don’t have permission to manage products.")
            return redirect("products_list")
        messages.info(request, "Sign in with a staff account to manage products.")
        from django.contrib.auth.views import redirect_to_login
        return redirect_to_login(request.get_full_path(), login_url=reverse("login"))
    return wrapped


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, "product_detail.html", {"product": product})


@staff_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            messages.success(request, f"{product.name} was added to your products.")
            return redirect("product_detail", pk=product.pk)
    else:
        form = ProductForm()
    return render(request, "product_form.html", {"form": form, "page_title": "Add a product", "submit_label": "Create product"})


@staff_required
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save()
            messages.success(request, f"{product.name} was updated.")
            return redirect("product_detail", pk=product.pk)
    else:
        form = ProductForm(instance=product)
    return render(request, "product_form.html", {"form": form, "product": product, "page_title": "Edit product", "submit_label": "Save changes"})


@staff_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        name = product.name
        product.delete()
        messages.success(request, f"{name} was deleted.")
        return redirect("products_list")
    messages.warning(request, f"Review the details before deleting {product.name}.")
    return render(request, "product_confirm_delete.html", {"product": product})


def cart_detail(request):
    cart = request.session.get("cart", {})
    products = Product.objects.filter(pk__in=cart.keys())
    items = []
    total = Decimal("0.00")
    for product in products:
        quantity = min(int(cart.get(str(product.pk), 0)), product.quantity)
        if quantity:
            subtotal = product.price * quantity
            items.append({"product": product, "quantity": quantity, "subtotal": subtotal})
            total += subtotal
    return render(request, "cart.html", {"items": items, "total": total, "cart_count": sum(int(q) for q in cart.values())})


@require_POST
def cart_add(request, pk):
    product = get_object_or_404(Product, pk=pk)
    cart = request.session.get("cart", {})
    current = int(cart.get(str(pk), 0))
    if product.quantity > current:
        cart[str(pk)] = current + 1
        request.session["cart"] = cart
        messages.success(request, f"{product.name} added to your cart.")
    else:
        messages.warning(request, "There are no more units of this product available.")
    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(next_url)
    return redirect("cart_detail")


@require_POST
def cart_update(request, pk):
    cart = request.session.get("cart", {})
    product = get_object_or_404(Product, pk=pk)
    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1
        messages.warning(request, "Please enter a valid whole-number quantity. The quantity was reset to 1.")
    if quantity <= 0:
        cart.pop(str(pk), None)
        messages.success(request, f"{product.name} removed from your cart.")
    else:
        cart[str(pk)] = min(quantity, product.quantity)
        if quantity > product.quantity:
            messages.warning(request, f"Only {product.quantity} of {product.name} are available. Cart quantity adjusted.")
        else:
            messages.success(request, f"Cart quantity updated for {product.name}.")
    request.session["cart"] = cart
    return redirect("cart_detail")


@require_POST
def cart_remove(request, pk):
    cart = request.session.get("cart", {})
    product = Product.objects.filter(pk=pk).first()
    cart.pop(str(pk), None)
    request.session["cart"] = cart
    if product:
        messages.success(request, f"{product.name} removed from your cart.")
    else:
        messages.info(request, "That product was no longer in your cart.")
    return redirect("cart_detail")
