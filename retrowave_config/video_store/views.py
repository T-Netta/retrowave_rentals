from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from django.contrib import messages
from django.db.models import Count, Q 
from .models import Movie, Genre, UserProfile, RentalTransaction, TapeInventory

# 1. CATALOG HOME VIEW (With Multi-Filter, Pagination & Real Inventory Annotation)
def home_view(request):
    # Start with movies and count how many physical tape copies are set to 'Available'
    movie_list = Movie.objects.annotate(
        available_tape_count=Count(
            'tapes', 
            filter=Q(tapes__status__iexact='Available')
        )
    ).order_by('title')

    # Fetch filter choices for dropdown menus
    all_genres = Genre.objects.all().order_by('name')
    all_directors = Movie.objects.values_list('director', flat=True).distinct().order_by('director')

    # Capture GET parameters
    selected_genre = request.GET.get('genre', '').strip()
    selected_decade = request.GET.get('decade', '').strip()
    selected_director = request.GET.get('director', '').strip()

    # Apply Filters
    if selected_genre:
        movie_list = movie_list.filter(genre__id=selected_genre)
    if selected_director:
        movie_list = movie_list.filter(director=selected_director)
    if selected_decade:
        try:
            start_year = int(selected_decade)
            movie_list = movie_list.filter(release_year__range=(start_year, start_year + 9))
        except ValueError:
            pass

    # Pagination (25 items per page)
    page_number = request.GET.get('page', 1)
    paginator = Paginator(movie_list, 25)
    page_obj = paginator.get_page(page_number)

    context = {
        'movies': page_obj,
        'genres': all_genres,
        'directors': all_directors,
        'selected_genre': selected_genre,
        'selected_decade': selected_decade,
        'selected_director': selected_director,
    }
    return render(request, 'video_store/home.html', context)


# 2. CUSTOMERS MANAGEMENT DASHBOARD
def customers_view(request):
    profiles = UserProfile.objects.all()
    return render(request, 'video_store/customers.html', {'profiles': profiles})


# 3. ADD SELECTION TO SHOPPING CART
def add_to_cart(request, movie_id):
    if 'cart' not in request.session:
        request.session['cart'] = []
    
    cart = request.session['cart']
    if movie_id not in cart:
        cart.append(movie_id)
        # FIXED: Correct framework session save trigger flag
        request.session.modified = True
        messages.info(request, "默默 Movie loaded into terminal clipboard layout.")
        
    return redirect('home')


# 4. VIEW ACTIVE CART MANIFEST
def cart_view(request):
    cart_ids = request.session.get('cart', [])
    cart_movies = Movie.objects.filter(id__in=cart_ids)
    profiles = UserProfile.objects.all()
    
    return render(request, 'video_store/cart.html', {
        'cart_movies': cart_movies,
        'profiles': profiles
    })


# 5. PROCESS CHECKOUT TRANSACTION (Fixed Status Alignment Logic)
def checkout_view(request):
    if request.method == 'POST':
        profile_id = request.POST.get('profile_id')
        cart_ids = request.session.get('cart', [])
        
        if not profile_id:
            messages.error(request, "⚠️ Checkout Failed: No customer profile was selected.")
            return redirect('cart_view')
            
        if not cart_ids:
            messages.error(request, "⚠️ Checkout Failed: Your shopping cart is empty.")
            return redirect('cart_view')
            
        profile = get_object_or_404(UserProfile, id=profile_id)
        movies = Movie.objects.filter(id__in=cart_ids)
        
        for movie in movies:
            # Look up an available copy of this movie inside physical inventory
            assigned_tape = TapeInventory.objects.filter(movie=movie, status__iexact='Available').first()
            
            if assigned_tape:
                # FIXED: Directly update status to 'Rented' to match query logic
                assigned_tape.status = 'Rented'
                # Optional fallback if you keep the boolean column around:
                if hasattr(assigned_tape, 'is_available'):
                    assigned_tape.is_available = False
                assigned_tape.save()
                
                # Write receipt line binding transaction directly to TapeInventory object
                RentalTransaction.objects.create(
                    user=profile.user,
                    tape=assigned_tape,
                )
            else:
                messages.error(request, f"❌ Out of Stock: No physical cassettes available for '{movie.title}'.")
                return redirect('cart_view')
                
        # Clean session parameters on transaction completion
        request.session['cart'] = []
        messages.success(request, f"📟 TRANSACTION SECURED: Rental items ledgered to client: {profile.user.username}.")
        
    return redirect('home')


# NEW: REMOVE FROM CART ACTION VIEW
def remove_from_cart_view(request, movie_id):
    cart = request.session.get('cart', [])
    
    if movie_id in cart:
        cart.remove(movie_id)
        request.session['cart'] = cart
        request.session.modified = True
        messages.success(request, "💾 Cassette tape successfully ejected from terminal deck.")
    else:
        messages.warning(request, "⚠️ Target tape data packet not found in current deck allocation.")
        
    return redirect('cart_view')


# 6. CENTRAL METRICS TERMINAL VIEW
def analytics_view(request):
    genre_data = (
        Genre.objects.annotate(movie_count=Count('movies'))
        .values('name', 'movie_count')
        .order_by('-movie_count')
    )
    
    genre_labels = [item['name'] for item in genre_data]
    genre_counts = [item['movie_count'] for item in genre_data]

    decades = [1930, 1940, 1950, 1960, 1970, 1980, 1990, 2000]
    decade_labels = [f"{d}s" for d in decades]
    decade_counts = []
    
    for d in decades:
        count = Movie.objects.filter(release_year__range=(d, d + 9)).count()
        decade_counts.append(count)

    context = {
        'genre_labels': genre_labels,
        'genre_counts': genre_counts,
        'decade_labels': decade_labels,
        'decade_counts': decade_counts,
    }
    return render(request, 'video_store/analytics.html', context)