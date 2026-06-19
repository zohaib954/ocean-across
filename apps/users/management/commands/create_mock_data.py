import random
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from apps.users.models import UserProfile, Role
from apps.events.models import Event
from apps.enrollments.models import Enrollment
from datetime import datetime, timedelta


class Command(BaseCommand):
    help = 'Create mock data for testing'

    def handle(self, *args, **options):
        self.stdout.write('Creating mock data...\n')

        # Clear existing data
        User.objects.all().delete()

        # Create Seekers
        seeker_emails = [
            'seeker1@oceanacross.com',
            'seeker2@oceanacross.com',
            'seeker3@oceanacross.com',
            'alice@oceanacross.com',
            'bob@oceanacross.com',
        ]

        seekers = []
        for email in seeker_emails:
            user = User.objects.create_user(
                username=email.split('@')[0],
                email=email,
                password='SeekPass123'
            )
            UserProfile.objects.create(
                user=user,
                role=Role.SEEKER,
                is_email_verified=True
            )
            seekers.append(user)
            self.stdout.write(f'✓ Created Seeker: {email}')

        # Create Facilitators
        facilitator_emails = [
            'facilitator1@oceanacross.com',
            'facilitator2@oceanacross.com',
            'john@oceanacross.com',
            'jane@oceanacross.com',
        ]

        facilitators = []
        for email in facilitator_emails:
            user = User.objects.create_user(
                username=email.split('@')[0],
                email=email,
                password='FacilPass123'
            )
            UserProfile.objects.create(
                user=user,
                role=Role.FACILITATOR,
                is_email_verified=True
            )
            facilitators.append(user)
            self.stdout.write(f'✓ Created Facilitator: {email}')

        # Create Events
        event_templates = [
            {
                'title': 'Python for Beginners',
                'description': 'Learn Python basics from scratch. Perfect for absolute beginners!',
                'language': 'English',
                'location': 'New York, NY',
                'capacity': 30
            },
            {
                'title': 'Advanced JavaScript Workshop',
                'description': 'Deep dive into modern JavaScript. Covers ES6, async/await, and more.',
                'language': 'English',
                'location': 'San Francisco, CA',
                'capacity': 25
            },
            {
                'title': 'Data Science with Pandas',
                'description': 'Master data manipulation and analysis using Python Pandas.',
                'language': 'English',
                'location': 'Boston, MA',
                'capacity': 20
            },
            {
                'title': 'Web Development Bootcamp',
                'description': 'Full-stack web development. Frontend, Backend, and Databases.',
                'language': 'English',
                'location': 'Austin, TX',
                'capacity': 40
            },
            {
                'title': 'Machine Learning Fundamentals',
                'description': 'Introduction to ML concepts, algorithms, and applications.',
                'language': 'English',
                'location': 'Chicago, IL',
                'capacity': 35
            },
            {
                'title': 'React.js Masterclass',
                'description': 'Build modern UIs with React. Hooks, Context API, and State Management.',
                'language': 'English',
                'location': 'Los Angeles, CA',
                'capacity': 28
            },
        ]

        events = []
        base_time = datetime.now() + timedelta(days=1)

        for i, template in enumerate(event_templates):
            facilitator = random.choice(facilitators)
            start_time = base_time + timedelta(days=i*7, hours=random.randint(9, 16))
            end_time = start_time + timedelta(hours=random.randint(2, 4))

            event = Event.objects.create(
                title=template['title'],
                description=template['description'],
                language=template['language'],
                location=template['location'],
                starts_at=start_time,
                ends_at=end_time,
                capacity=template['capacity'],
                created_by=facilitator
            )
            events.append(event)
            self.stdout.write(f'✓ Created Event: {template["title"]} by {facilitator.email}')

        # Create Enrollments
        for event in events:
            # Random number of seekers enroll in each event
            # Cap to available seekers, event capacity, and range of 5-15
            num_enrollments = random.randint(5, min(15, event.capacity, len(seekers)))
            enrolled_seekers = random.sample(seekers, num_enrollments)

            for seeker in enrolled_seekers:
                Enrollment.objects.create(
                    event=event,
                    seeker=seeker,
                    status='enrolled'
                )

            self.stdout.write(
                f'✓ Created {num_enrollments} enrollments for: {event.title}'
            )

        # Print summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write('MOCK DATA CREATED SUCCESSFULLY!\n')
        self.stdout.write(f'✓ Seekers: {len(seekers)}')
        self.stdout.write(f'✓ Facilitators: {len(facilitators)}')
        self.stdout.write(f'✓ Events: {len(events)}')

        self.stdout.write('\n' + 'TEST CREDENTIALS'.center(50))
        self.stdout.write('='*50)
        self.stdout.write('\nSeeker Account:')
        self.stdout.write('  Email: seeker1@oceanacross.com')
        self.stdout.write('  Password: SeekPass123\n')

        self.stdout.write('Facilitator Account:')
        self.stdout.write('  Email: facilitator1@oceanacross.com')
        self.stdout.write('  Password: FacilPass123\n')
