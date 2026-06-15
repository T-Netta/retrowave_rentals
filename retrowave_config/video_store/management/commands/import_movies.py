import csv
from django.core.management.base import BaseCommand
from video_store.models import Movie, Genre

class Command(BaseCommand):
    help = 'Populates the database with movies from imdb_top_1000.csv'

    def handle(self, *args, **options):
        csv_file_path = 'imdb_top_1000.csv'
        
        self.stdout.write(self.style.NOTICE('Starting movie import...'))
        
        try:
            with open(csv_file_path, mode='r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                count = 0
                
                for row in reader:
                    # 1. Clean the release year (handles strings or text artifacts safely)
                    raw_year = row.get('Released_Year', '').strip()
                    try:
                        # Extract just the digits or fall back if it fails
                        year = int(''.join(filter(str.isdigit, raw_year)))
                    except ValueError:
                        year = 2000 # default fallback year if text is completely corrupted
                    
                    # 2. Extract and handle genres (Split strings like "Action, Sci-Fi" into separate genres)
                    raw_genres = row.get('Genre', '').split(',')
                    # We grab the first primary genre listed to fit our current database architecture
                    primary_genre_name = raw_genres[0].strip() if raw_genres else "General"
                    
                    # Get the genre from DB or create it if it doesn't exist yet
                    genre_obj, created = Genre.objects.get_or_create(name=primary_genre_name)
                    
                    # 3. Prevent duplicate movies from creating errors
                    title = row.get('Series_Title', '').strip()
                    director = row.get('Director', '').strip()
                    plot = row.get('Overview', '').strip()
                    
                    # Check if the movie already exists
                    if not Movie.objects.filter(title=title, release_year=year).exists():
                        Movie.objects.create(
                            title=title,
                            director=director,
                            release_year=year,
                            plot_summary=plot,
                            genre=genre_obj
                        )
                        count += 1
                        
            self.stdout.write(self.style.SUCCESS(f'Successfully imported {count} new movies into PostgreSQL!'))
            
        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f"Could not find '{csv_file_path}'. Make sure it is right next to manage.py!"))