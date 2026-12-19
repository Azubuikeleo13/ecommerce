from django.db import models

# Create your models here.

class Product(models.Model):

    name = models.CharField()
    description = models.TextField()
    price = models.DecimalField()
    quantity = models.IntegerField()
    color = models.CharField()
    image = models.ImageField(upload_to="products/", blank=True, null=True)

    def __str__(self):
        return f"Name: {self.name}, Price: {self.price}, Quantity: {self.quantity}"
    
