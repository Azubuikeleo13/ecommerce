from savedItems.views import saved_list, saved_remove, save_item
from django.urls import path

urlpatterns = [
    path("saved/", saved_list, name="saved_list"),
    path("saved/<int:pk>/remove/", saved_remove, name="saved_remove"),
    path("saved/add/<int:productId>/", save_item, name="save_item"),
]
