from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

# 1. USER PROFILE (Extends built-in User with a rental balance)
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    rental_balance = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)

    def __str__(self):
        return f"{self.user.username}'s Retro Profile"


# 2. GENRE MODEL
class Genre(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


# 3. MOVIE CATALOG MODEL (Many-to-One with Genre)
class Movie(models.Model):
    title = models.CharField(max_length=200)
    director = models.CharField(max_length=100)
    release_year = models.IntegerField()
    plot_summary = models.TextField()
    genre = models.ForeignKey(Genre, on_delete=models.PROTECT, related_name='movies')
    is_available = models.BooleanField(default=True) 

    def __str__(self):
        return f"{self.title} ({self.release_year})"


# 4. TAPE INVENTORY MODEL (The physical VHS cassettes)
class TapeInventory(models.Model):
    STATUS_CHOICES = [
        ('AVAILABLE', 'Available'),
        ('RENTED', 'Rented'),
        ('MAINTENANCE', 'Maintenance/Rewinding'),
    ]
    
    tape_serial = models.CharField(max_length=50, unique=True) 
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='tapes')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='AVAILABLE')

    class Meta:
        verbose_name_plural = "Tape Inventories"

    def __str__(self):
        return f"{self.movie.title} [Tape ID: {self.tape_serial}]"


# 5. RENTAL TRANSACTION MODEL (Tracks checkout, due dates, and returns)
class RentalTransaction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='rentals')
    tape = models.ForeignKey(TapeInventory, on_delete=models.CASCADE, related_name='transactions')
    
    checkout_date = models.DateTimeField(auto_now_add=True)
    due_date = models.DateTimeField(default=timezone.now() + timedelta(days=3))
    actual_return_date = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} rented {self.tape.movie.title}"