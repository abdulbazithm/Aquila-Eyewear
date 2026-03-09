from django.contrib import admin
from .models import Product, Profile, Address, Cart, CartItem, Order, OrderItem

admin.site.register(Product)
admin.site.register(Profile)
admin.site.register(Address)
admin.site.register(Cart)
admin.site.register(CartItem)
admin.site.register(Order)
admin.site.register(OrderItem)