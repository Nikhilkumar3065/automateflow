from django.contrib import admin
from rest_framework.authtoken.models import TokenProxy


if admin.site.is_registered(TokenProxy):
    admin.site.unregister(TokenProxy)