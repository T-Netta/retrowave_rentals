from django.contrib import admin
from .models import UserProfile, Genre, Movie, TapeInventory, RentalTransaction


class TapeInventoryInline(admin.TabularInline):
    model = TapeInventory
    extra = 3  # Automatically displays 3 blank barcode rows on every movie page

@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ('title', 'director', 'release_year')
    inlines = [TapeInventoryInline]



# Registering your models so they show up in the Django Admin panel
admin.site.register(UserProfile)
admin.site.register(Genre)
admin.site.register(TapeInventory)
admin.site.register(RentalTransaction)