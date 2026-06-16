import os
from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from django.contrib import messages
from django.db.models import Count, Q 
from django.http import JsonResponse  # Added for the AJAX pipeline

# Mistral SDK Setup
from mistralai.client import Mistral

from .models import Movie, Genre, UserProfile, RentalTransaction, TapeInventory


# 1. CENTRAL CATALOG HOME (Cleaned of Blocking AI Logic)
def home_view(request):
    # Start with movies and count physical available tape allocations
    movie_list = Movie.objects.annotate(
        available_tape_count=Count(
            'tapes', 
            filter=Q(tapes__status__iexact='Available')
        )
    ).order_by('title')

    # Fetch filter configurations
    all_genres = Genre.objects.all().order_by('name')
    all_directors = Movie.objects.values_list('director', flat=True).distinct().order_by('director')

    # Capture standard GET parameters
    selected_genre = request.GET.get('genre', '').strip()
    selected_decade = request.GET.get('decade', '').strip()
    selected_director = request.GET.get('director', '').strip()

    # Apply Standard Grid Filters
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

    # Pagination handling (25 entries per terminal sequence)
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


# 2. CUSTOMERS DASHBOARD
def customers_view(request):
    profiles = UserProfile.objects.all()
    return render(request, 'video_store/customers.html', {'profiles': profiles})


# 3. ADD TO SHOPPING CART
def add_to_cart(request, movie_id):
    if 'cart' not in request.session:
        request.session['cart'] = []
    
    cart = request.session['cart']
    if movie_id not in cart:
        cart.append(movie_id)
        request.session.modified = True
        messages.info(request, "💾 Movie loaded into terminal clipboard layout.")
        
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


# 5. PROCESS CHECKOUT TRANSACTION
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
            assigned_tape = TapeInventory.objects.filter(movie=movie, status__iexact='Available').first()
            
            if assigned_tape:
                assigned_tape.status = 'Rented'
                if hasattr(assigned_tape, 'is_available'):
                    assigned_tape.is_available = False
                assigned_tape.save()
                
                RentalTransaction.objects.create(
                    user=profile.user,
                    tape=assigned_tape,
                )
            else:
                messages.error(request, f"❌ Out of Stock: No physical cassettes available for '{movie.title}'.")
                return redirect('cart_view')
                
        request.session['cart'] = []
        messages.success(request, f"📟 TRANSACTION SECURED: Rental items ledgered to client: {profile.user.username}.")
        
    return redirect('home')


# REMOVE FROM CART ACTION VIEW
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


# 6. CENTRAL METRICS VIEW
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


# 📟 7. ISOLATED ASYNC AI CONNECTOR (New AJAX Terminal Route)
# 📟 7. ISOLATED ASYNC AI CONNECTOR (New AJAX Terminal Route)
def ai_chat_api(request):
    user_query = request.GET.get('ai_query', '').strip()
    if not user_query:
        return JsonResponse({'error': 'No query processed'}, status=400)
        
    # Grab context to pass to Mistral
    context_movies = Movie.objects.all()[:20]
    movie_list_string = ", ".join([f"{m.title} ({m.genre.name if hasattr(m.genre, 'name') else m.genre})" for m in context_movies])
    
    try:
        api_key = os.environ.get("MISTRAL_API_KEY")
        if not api_key:
            return JsonResponse({'response': "⚠️ CONFIG ERROR: MISTRAL_API_KEY missing from system console environment variables."})
            
        client = Mistral(api_key=api_key)
        response = client.chat.complete(
            model="mistral-small-latest",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a charismatic, ultra-helpful 1980s video store clerk assisting a specific customer "
                        "one-on-one. Speak directly to them using personal pronouns like 'you', 'your', and 'yours'. "
                        "Never acknowledge the background code, database context, or list formatting out loud. "
                        "Keep your tone highly engaging, casual, and direct. Start your transmission immediately with natural, "
                        "personalized phrases like 'Based on what you're hunting for, I think these cassettes match your vibe perfectly:' "
                        "or 'According to your request, these are the exact options you need to slide into your deck tonight:'"
                    )
                },
                {
                    "role": "user",
                    "content": f"The user wants a movie matching this vibe: '{user_query}'. "
                               f"Out of this exact list of video store movies, pick the best 2-3 matches and briefly explain to them why they fit: {movie_list_string}"
                }
            ]
        )
        return JsonResponse({'response': response.choices[0].message.content})
    except Exception as e:
        return JsonResponse({'response': f"⚠️ Mainframe Connection Fault: {str(e)}"})
    user_query = request.GET.get('ai_query', '').strip()
    if not user_query:
        return JsonResponse({'error': 'No query processed'}, status=400)
        
    # Grab context to pass to Mistral
    context_movies = Movie.objects.all()[:20]
    movie_list_string = ", ".join([f"{m.title} ({m.genre.name if hasattr(m.genre, 'name') else m.genre})" for m in context_movies])
    
    try:
        api_key = os.environ.get("MISTRAL_API_KEY")
        if not api_key:
            return JsonResponse({'response': "⚠️ CONFIG ERROR: MISTRAL_API_KEY missing from system console environment variables."})
            
        client = Mistral(api_key=api_key)
        response = client.chat.complete(
            model="mistral-small-latest",
            messages=[
                {
                    "role": "user",
                    "content": f"The user wants a movie matching this vibe: '{user_query}'. Out of this exact list of video store movies, pick the best 2-3 matches and briefly explain why: {movie_list_string}"
                }
            ]
        )
        return JsonResponse({'response': response.choices[0].message.content})
    except Exception as e:
        return JsonResponse({'response': f"⚠️ Mainframe Connection Fault: {str(e)}"})