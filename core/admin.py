from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from core.models import User


# class CustomUserAdmin(UserAdmin):

#     def has_module_permission(self, request):
#         return request.user.is_superuser

admin.site.register(User)
