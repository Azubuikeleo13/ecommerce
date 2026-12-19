from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from productSystem.models import Product
from .models import SavedItem
from django.utils.http import url_has_allowed_host_and_scheme
from django.urls import reverse
from django.contrib import messages
from django.views.decorators.http import require_POST


# Create your views here.

@login_required
def saved_list(request):
    saved_items = request.user.savedItems.select_related("product").all()
    cart_count = sum(int(quantity) for quantity in request.session.get("cart", {}).values())
    return render(request, "saved_items.html", {"saved_items": saved_items, "cart_count": cart_count})

@login_required
@require_POST
def saved_remove(request, pk):
    saved_item = get_object_or_404(SavedItem, pk=pk, user=request.user)
    name = saved_item.product.name
    saved_item.delete()
    messages.success(request, f"{name} removed from your saved items.")
    return redirect("saved_list")

@login_required
@require_POST
def save_item(request, productId):
    product = get_object_or_404(Product, id=productId)
    _, created = SavedItem.objects.get_or_create(user=request.user, product=product)
    if created:
        messages.success(request, f"Saved {product.name} for later.")
    else:
        messages.info(request, f"{product.name} is already in your saved items.")

    next_url = request.POST.get("next")
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        next_url = reverse("product_detail", args=[product.pk])
    return redirect(next_url)
