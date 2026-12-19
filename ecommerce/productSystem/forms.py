from django import forms

from .models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "description", "price", "quantity", "color", "image"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Everyday tote bag"}),
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "What makes this product special?"}),
            "price": forms.NumberInput(attrs={"min": "0", "step": "0.01", "placeholder": "0.00"}),
            "quantity": forms.NumberInput(attrs={"min": "0", "step": "1", "placeholder": "0"}),
            "color": forms.TextInput(attrs={"placeholder": "e.g. Forest green"}),
        }
