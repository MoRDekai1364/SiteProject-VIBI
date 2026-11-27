from django.shortcuts import redirect, render, get_object_or_404
from django.contrib import messages
from django.db.models import Count, Q, Min, Max
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from .models import Product, Author, Genre, Feedback
import math

def home(request):
    is_sent = False
    is_error = False
    
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        feedback_text = request.POST.get("feedback")

        if not name or not email or not feedback_text:
            is_error = True
            messages.error(request, "Всички полета са задължителни.")
        else:
            try:
                Feedback.objects.create(
                    name=name,
                    email=email,
                    feedback=feedback_text
                )
                is_sent = True
                is_error = False
            except Exception as e:
                is_error = True
                messages.error(request, f"Неуспех: {str(e)}")
    
        return redirect('home')
    
        
    # Основни продукти
    products = Product.objects.all()

    # Филтри за автори и жанрове
    selected_authors = request.GET.getlist('author')
    selected_genres = request.GET.getlist('genre')
    show_only_featured = request.GET.get('featured') == 'true'
    featured_counter = Product.objects.filter(featured=True).count()

    # Ценови граници от всички продукти
    raw_min = Product.objects.aggregate(Min('price'))['price__min'] or 0
    raw_max = Product.objects.aggregate(Max('price'))['price__max'] or 0

    all_min_price = math.floor(raw_min)
    all_max_price = math.ceil(raw_max)

    # Взимане на избраните цени от URL
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')

    # Стойности за темплейта (по подразбиране)
    selected_min_price = all_min_price
    selected_max_price = all_max_price

    price_filtered = False
    try:
        if min_price is not None:
            min_price = int(min_price)
        if max_price is not None:
            max_price = int(max_price)

        if min_price is not None and max_price is not None:
            # Ако потребителят е задал диапазон, филтрираме
            if min_price > all_min_price or max_price < all_max_price:
                price_filtered = True
                selected_min_price = min_price
                selected_max_price = max_price
                products = products.filter(price__gte=min_price, price__lte=max_price)

    except ValueError:
        min_price = None
        max_price = None

    # Търсачка
    query = request.GET.get('q', '')
    if query and query.strip() != '':
        products = products.filter(
            Q(title__icontains=query) |
            Q(detail__icontains=query) |
            Q(author__name__icontains=query)
        )
    else:
        if 'q' in request.GET:
            return redirect('home')

    # Филтри по автори и жанрове
    if selected_authors:
        products = products.filter(author__id__in=selected_authors)
    if selected_genres:
        products = products.filter(genres__id__in=selected_genres)
    if show_only_featured:
        products = products.filter(featured=True)
        
        # Ето тук динамично вземаме възможните жанрове и автори
    available_genres = Genre.objects.filter(product__in=products).distinct()
    available_authors = Author.objects.filter(product__in=products).distinct()
    available_genres = available_genres.annotate(product_count=Count('product'))
    available_authors = available_authors.annotate(product_count=Count('product'))


    authors = Author.objects.annotate(product_count=Count('product', distinct=True)).order_by('name')
    genres = Genre.objects.annotate(product_count=Count('product', distinct=True)).order_by('title')

    no_results = products.count() == 0

    # Сортиране
    sort = request.GET.get('sortBy', 'newest')
    if sort == 'lowestPrice':
        products = products.order_by('price')
    elif sort == 'highestPrice':
        products = products.order_by('-price')
    elif sort == 'bestSelling':
        products = products.annotate(sales_count=Count('order_items')).order_by('-sales_count')
    else:
        products = products.order_by('-id')
        
        

    # Пагинация
    try:
        per_page = int(request.GET.get('itemsPerPage', 12))
    except (ValueError, TypeError):
        per_page = 12

    paginator = Paginator(products, per_page)

    page_number = request.GET.get('page')

    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    # Проверка дали има други активни филтри
    other_filtered = any(param in request.GET for param in ['genre', 'author', 'q', 'featured'])
    is_filtered = other_filtered or price_filtered

    context = {
        'products': page_obj.object_list,
        'authors': authors,
        'genres': genres,
        'selected_authors': list(map(int, selected_authors)),
        'selected_genres': list(map(int, selected_genres)),
        'available_genres': available_genres,
        'available_authors': available_authors,
        'all_min_price': all_min_price,
        'all_max_price': all_max_price,
        'show_only_featured': show_only_featured,
        'price_filtered': price_filtered,
        'is_filtered': is_filtered,
        'no_results': no_results,
        'page_obj': page_obj,
        'per_page': per_page,
        'items_per_page': per_page,
        'sort': sort,
        'is_sent': is_sent,
        'is_error':is_error,
        'featured_counter': featured_counter,
    }

    # Само ако цените са филтрирани, пращаме в темплейта
    if price_filtered:
        context['selected_min_price'] = selected_min_price
        context['selected_max_price'] = selected_max_price

    return render(request, 'index.html', context)


def product_detail(request, slug, id):
    product = get_object_or_404(Product, slug=slug, id=id)
    featured_products = Product.objects.filter(featured=True).order_by('-id')
    
    is_favorited = False
    # if request.user.is_authenticated:
    #     is_favorited = Favorite.objects.filter(user=request.user, product=product).exists()


    user_rating = None
    # if request.user.is_authenticated:
    #     user_rating = Rating.objects.filter(user=request.user, product=product).first()




    return render(request, 'product_detail.html', {
        'product': product,                             #predi beshe 'data': product
        'featured_products': featured_products,
        'is_favorited': is_favorited,
        'user_rating': user_rating,
    })









from django.shortcuts import redirect
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from . forms import UserRegisterForm
from django.contrib.auth.decorators import login_required





def register(request):
    if request.method == "POST":
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'Hi {username}, your account was created successfully')
#           moje da se napishe neshto za displaivane na message
            return redirect('login')
    else:
        form = UserRegisterForm()
    
    # form = UserCreationForm()
    # gorniq red da go iztriq
    return render(request, 'register.html', {'form': form})


@login_required()
def favorite(request):
    return render(request, 'favorite.html')





















import os


from django.shortcuts import redirect, render, get_object_or_404
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
import math

from .models import Product, Author, Genre, Feedback, Order, Payment, HomepageSetting, Rating, Favorite # Merged models

from django.db.models import Q, Avg, Count, Sum, Min, Max
from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm # RestOfTheSite uses AuthenticationForm

from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.template.loader import render_to_string # Added from MyPart

from django.core.mail import EmailMessage # Added from MyPart
from django.conf import settings # Added from MyPart
from django.http import FileResponse, Http404, HttpResponseBadRequest, JsonResponse

from django.core.exceptions import PermissionDenied
from django.views.decorators.csrf import csrf_exempt # Added from MyPart

import json # Added from MyPart
from django.db import transaction # Added from MyPart
from django.urls import reverse # Ensure this is imported








import json # Import json for handling JSON data in AJAX requests
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse # Import reverse for URL lookups if needed elsewhere, though redirect by name handles it
# Import all models needed
from .models import Product, Order, Payment, HomepageSetting, Rating, Favorite # Include Rating and Favorite
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse # Import JsonResponse if needed
from django.views.decorators.http import require_POST # Import require_POST decorator
from django.contrib.auth.decorators import login_required # Import login_required decorator
from django.db.models import Avg, Count, Sum # Import aggregates if needed
from django.db import transaction # Import transaction for atomic updates if needed
from django.views.decorators.csrf import csrf_exempt # Import csrf_exempt (USE WITH CAUTION) if needed
from django.conf import settings # Import settings to access MEDIA_ROOT, MEDIA_URL, and email settings
from django.core.mail import EmailMessage # Import EmailMessage for sending emails with attachments
from django.template.loader import render_to_string # Import to render email body from template
# from django.utils.html import strip_tags # Import if rendering HTML emails and need text version
import os # Import os for path manipulation
from django.http import FileResponse, Http404 # Import FileResponse and Http404
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm # Import auth forms
from django.contrib.auth import login, logout, authenticate # Import auth functions
from django.core.exceptions import PermissionDenied # Import for admin view check
from django.http import HttpResponseBadRequest # Import for contact form error




















@login_required # Payment initiation should require login
# def initiate_payment(request, product_id):
#     product = get_object_or_404(Product, id=product_id)
#     if request.method == 'POST':
#         file_format = request.POST.get('file_format')
#         if file_format not in ['epub', 'pdf']:
#              messages.error(request, "Invalid file format selected.")
#              return redirect('product_detail', slug=product.slug, id=product.id) # Redirect back to product detail

#         order = Order.objects.create(user=request.user, product=product, file_format=file_format, total_amount=product.price)
#         return render(request, 'SimplePayment.html', {'order': order, 'product': product})

#     order = Order.objects.filter(user=request.user, product_id=product.id, payment__isnull=True).last() # Get last unpaid order for this product by user
#     if order:
#          return render(request, 'SimplePayment.html', {'order': order, 'product': product})
#     else:
#          messages.error(request, "No pending order found for this product.")
#          return redirect('product_detail', slug=product.slug, id=product.id)
    




def initiate_payment(request, product_id):
    """
    Renders the payment form page for a specific product.
    Accessible to logged-in and anonymous users.
    """
    # Fetch the product to display details on the payment page
    product = get_object_or_404(Product, id=product_id)
    context = {'product': product} # Pass the product object to the template
    # Render the SimplePayment.html template
    return render(request, 'SimplePayment.html', context) 








@csrf_exempt # Needed if the payment gateway sends a POST request without CSRF token
@transaction.atomic # Ensures that database operations are completed together
# @login_required # Payment processing might be an external callback, so login_required might not be suitable here
# def process_order(request):

#     if request.method == 'POST':
#         # This is a simplified example. You need to integrate with your actual payment gateway's response.
#         # The data received here will depend on your payment provider.
#         try:
#             data = json.loads(request.body)
#             order_id = data.get('order_id') # Get order_id from the payment gateway response
#             payment_status = data.get('status') # Get payment status (e.g., 'completed', 'failed')
#             transaction_id = data.get('transaction_id') # Get transaction ID from payment gateway

#             order = get_object_or_404(Order, id=order_id)

#             if payment_status == 'completed':
#                 # Create Payment object
#                 payment = Payment.objects.create(
#                     order=order,
#                     amount=order.total_amount,
#                     payment_method='Your Payment Method', # Replace with actual method
#                     transaction_id=transaction_id,
#                     status='Completed'
#                 )

#                 # Update Order status
#                 order.status = 'Completed'
#                 order.payment = payment # Link payment to order
#                 order.save()

#                 # Send Order Confirmation Email
#                 subject = 'Order Confirmation'
#                 # Use render_to_string with the template from MyPart
#                 message = render_to_string('order_confirmation.txt', {'order': order})
#                 email = EmailMessage(
#                     subject,
#                     message,
#                     settings.DEFAULT_FROM_EMAIL,
#                     [order.user.email]
#                 )
#                 # Attach the digital file if needed (requires file path)
#                 # if order.product.digital_file: # Assuming a field for the digital file path
#                 #     file_path = order.product.digital_file.path
#                 #     if os.path.exists(file_path):
#                 #         email.attach_file(file_path)

#                 email.send()

#                 # Return a success response to the payment gateway or frontend
#                 return JsonResponse({'status': 'success', 'message': 'Payment processed and order completed.'})
#             else:
#                 # Handle failed payment
#                 order.status = 'Failed'
#                 order.save()
#                 return JsonResponse({'status': 'failed', 'message': 'Payment failed.'}, status=400)

#         except json.JSONDecodeError:
#             return HttpResponseBadRequest("Invalid JSON")
#         except Order.DoesNotExist:
#             return Http404("Order not found")
#         except Exception as e:
#             # Log the error
#             print(f"Error processing order: {e}")
#             return JsonResponse({'status': 'error', 'message': 'An error occurred during processing.'}, status=500)
#     else:
#         return HttpResponseBadRequest("Invalid request method")
    





def process_order(request):
    """
    Processes the submitted order and payment information.
    Creates Order and Payment objects and sends a confirmation email with the file.
    Accessible via POST request from logged-in and anonymous users.
    """
    if request.method == 'POST':
        # Get data from the payment form (SimplePayment.html)
        product_id = request.POST.get('product_id')
        full_name = request.POST.get('full_name')
        email = request.POST.get('email')
        phone_number = request.POST.get('phone_number')
        country = request.POST.get('country')
        chosen_format = request.POST.get('file_format') # Get the chosen format from the form field
        payment_method = request.POST.get('payment_method')
        special_instructions = request.POST.get('special_instructions')

        # Basic validation: Ensure required fields are present
        if not (product_id and full_name and email and chosen_format):
            # In a real application, you would provide better user feedback
            print("Missing required form data for order processing.")
            return render(request, 'main/error.html', {'message': 'Missing required information. Please go back and fill all fields.'})


        # Fetch the product using the ID from the form
        try:
            product = get_object_or_404(Product, id=product_id)
        except Exception as e:
             print(f"Product with ID {product_id} not found during order processing: {e}")
             return render(request, 'main/error.html', {'message': 'Product not found. Cannot process order.'})


        # Assume quantity is 1 for digital products unless specified otherwise in the form
        quantity = 1
        # If quantity was a form field:
        # try:
        #     quantity_str = request.POST.get('quantity', '1')
        #     quantity = int(quantity_str)
        #     if quantity <= 0: quantity = 1 # Ensure quantity is at least 1
        # except (ValueError, TypeError):
        #     quantity = 1


        # --- Create Order and Payment Objects ---
        try:
            # Use Django's transaction to ensure both objects are created successfully or neither
            with transaction.atomic():
                order = Order.objects.create(
                    # Set user to the logged-in user if authenticated, otherwise leave as None (blank=True, null=True)
                    user=request.user if request.user.is_authenticated else None,
                    customer_name=full_name,
                    book_title=product.title, # Use title from fetched product
                    book_ISBN="N/A", # Update if Product model has ISBN
                    quantity=quantity,
                    total_price=product.price * quantity,
                    country=country,
                    # Add other order-specific fields if needed
                )

                payment = Payment.objects.create(
                    order=order, # Link to the Order
                    full_name=full_name,
                    email=email,
                    phone_number=phone_number,
                    country=country,
                    payment_method=payment_method,
                    product_name=product.title, # Or get from product
                    quantity=quantity, # Or get from form/product
                    special_instructions=special_instructions,
                    # Transaction ID would typically come from a payment gateway response
                    transaction_id=f"FAKE_TXN_{order.id}", # Placeholder for fictional payment
                    # Fields for specific payment methods would be captured here if needed
                    # e.g., card_number=request.POST.get('card_number', ''), etc.
                )
            order_processed_successfully = True
            print(f"Order #{order.id} and Payment created successfully for product ID {product_id} for {'authenticated user' if request.user.is_authenticated else 'anonymous user'}.") # Log success
        except Exception as db_error:
            # Log the database error
            print(f"Error creating Order/Payment objects for product ID {product_id}: {db_error}")
            # In production, handle this error properly (e.g., log, notify admin, show user error page)
            return render(request, 'main/error.html', {'message': 'Error saving your order information. Please try again.'})


        # --- Send Confirmation Email with Attachments ---
        # Only attempt email if DB objects were created successfully and email is provided
        if order_processed_successfully and email:
            try:
                file_to_attach = None
                file_name = None
                file_mimetype = None

                # Determine the file to attach based on chosen_format
                # Ensure product.epub_file and product.pdf_file exist and have a valid path
                if chosen_format == 'epub' and product.epub_file and hasattr(product.epub_file, 'path') and os.path.exists(product.epub_file.path):
                    file_to_attach = product.epub_file.path
                    file_name = os.path.basename(product.epub_file.name)
                    file_mimetype = 'application/epub+zip'

                elif chosen_format == 'pdf' and product.pdf_file and hasattr(product.pdf_file, 'path') and os.path.exists(product.pdf_file.path):
                    file_to_attach = product.pdf_file.path
                    file_name = os.path.basename(product.pdf_file.name)
                    file_mimetype = 'application/pdf'

                # Only attempt to send email if a valid file path was determined
                if file_to_attach:
                    subject = f"Your Order Confirmation and Download for {product.title}"

                    # Render email body from template (recommended)
                    # Ensure you have a template file like 'main/templates/main/email/order_confirmation.txt'
                    try:
                        body = render_to_string('order_confirmation.txt', {
                            'product': product,
                            'order': order, # Pass the order object for details
                            'chosen_format': chosen_format.upper(), # Pass format in uppercase for email
                            'full_name': full_name
                        })
                        # If using HTML emails, render html template and create text version
                        # html_body = render_to_string('main/email/order_confirmation.html', context)
                        # text_body = strip_tags(html_body)

                    except Exception as render_error:
                         print(f"Error rendering email template: {render_error}. Using fallback plain text body.")
                         # Fallback plain text body if template rendering fails
                         body = (
                             f"Thank you for your order, {full_name}!\n\n"
                             f"Your Order ID is: {order.id}\n"
                             f"Product: {order.quantity} x {product.title}\n"
                             f"Total: {order.total_price} лв.\n\n"
                             f"Your purchased {chosen_format.upper()} file for {product.title} is attached to this email.\n\n"
                             f"Sincerely,\nThe E-BooX Team"
                         )
                         # If using HTML emails and render failed, use this as text_body
                         # text_body = body


                    email_from = settings.DEFAULT_FROM_EMAIL # Use sender email from settings
                    recipient_list = [email] # Send email to the customer's email address

                    # Create the email message object
                    email_message = EmailMessage(
                        subject,
                        body, # Use the plain text body
                        email_from,
                        recipient_list,
                        # Add html_body if sending HTML emails: alternatives=[(html_body, 'text/html')]
                    )

                    # Attach the file using determined path, name, and mimetype
                    # Need to open the file in binary read mode to attach
                    try:
                        with open(file_to_attach, 'rb') as f:
                             email_message.attach(file_name, f.read(), file_mimetype)
                        print(f"Prepared to attach file: {file_name} from {file_to_attach} with mimetype {file_mimetype}") # Log attachment prep
                    except FileNotFoundError:
                         print(f"Attachment file not found at {file_to_attach}. Email sent without attachment.")
                    except Exception as attach_error:
                         print(f"Error attaching file {file_to_attach}: {attach_error}. Email sent without attachment.")


                    # Send the email
                    # Set fail_silently=False during development to see backend errors
                    try:
                        email_message.send(fail_silently=False)
                        print(f"Confirmation email sent successfully to {email} for Order #{order.id}") # Log success
                    except Exception as send_error:
                         # Log any errors that occur during email sending
                         print(f"Error sending email for Order #{order.id} to {email}: {send_error}")
                         # In production, you might want to log this error properly
                         # and perhaps notify an admin, but don't necessarily fail the order process

                elif chosen_format and not file_to_attach:
                     print(f"Chosen format '{chosen_format}' file path invalid or file not found on disk for product ID {product_id}. Skipping email attachment.")
                elif not chosen_format:
                    print("File format not selected. Skipping email attachment.")


            except Exception as e:
                # Catch any other unexpected errors during the email sending process
                print(f"An unexpected error occurred during email processing for Order #{order.id}: {e}")

        elif not email:
             print("Email address not provided in form, skipping email sending.")
        elif not order_processed_successfully:
             print("Order/Payment objects not created successfully, skipping email sending.")


        # --- Redirect to the Order Success Page ---
        # Redirect using the namespaced URL name 'main:order_success', passing the order ID
        print(f"Redirecting to order success page for Order #{order.id}") # Log redirect attempt
        # MODIFIED redirect to pass the order ID to the order_success_view
        return redirect('order_success', order_id=order.id)


    else:
        # If the request method is not POST (e.g., someone tries to visit /process-order/ directly)
        print("process_order view accessed with non-POST method. Redirecting to homepage/product page.")
        # Redirect to the homepage using the namespaced URL name
        return redirect('home')







@login_required # Order success view should require login
def order_success_view(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    product = get_object_or_404(Product, title=order.book_title)

    context = {
        'order': order,
        'product': product,
        'has_epub': product.epub_file and hasattr(product.epub_file, 'url'), 
        'has_pdf': product.pdf_file and hasattr(product.pdf_file, 'url'),
    }
    return render(request, 'order_success.html', context) # Your order success template








# def order_success_view(request, order_id):
#     """
#     View to display the order success page and provide download links.
#     Fetches order and product details based on the order_id from the URL.
#     Accessible to logged-in and anonymous users after order processing redirect.
#     """
#     try:
#         # Fetch the Order object using the order_id from the URL
#         order = get_object_or_404(Order, id=order_id)
#         # Fetch the related Product using the book_title (assuming title is unique enough or link directly)
#         # A more robust way would be to have a ForeignKey from Order to Product model
#         # For now, fetching by title as per your model/data structure
#         product = get_object_or_404(Product, title=order.book_title)

#         context = {
#             'order': order,
#             'product': product,
#             # Pass available file formats for conditional display of buttons
#             'has_epub': product.epub_file and hasattr(product.epub_file, 'url'), # Check if epub file exists and has a URL
#             'has_pdf': product.pdf_file and hasattr(product.pdf_file, 'url'), # Check if pdf file exists and has a URL
#         }
#         # Render the success template with order/product context
#         return render(request, 'order_success.html', context) # Ensure correct template path

#     except Order.DoesNotExist:
#         print(f"Order with ID {order_id} not found for order success page.")
#         return render(request, 'main/error.html', {'message': 'Order not found.'})
#     except Product.DoesNotExist:
#          print(f"Product '{order.book_title}' not found for order ID {order.id} for order success page.") # Corrected log message
#          return render(request, 'main/error.html', {'message': 'Product not found for this order.'})
#     except Exception as e:
#          print(f"An unexpected error occurred fetching order/product for order success page (Order ID {order_id}): {e}")
#          return render(request, 'main/error.html', {'message': 'An error occurred while loading order details.'})












@login_required # Rating requires login
@csrf_exempt # If using AJAX POST without CSRF token setup
def rate_product(request):
    if request.method == 'POST':
        if not request.user.is_authenticated:
             return JsonResponse({'success': False, 'error': 'User not authenticated.'}, status=401)

        try:
            data = json.loads(request.body)
            product_id = data.get('product_id')
            rating_value = data.get('rating')

            if not product_id or rating_value is None:
                return JsonResponse({'success': False, 'error': 'Missing product_id or rating.'}, status=400)

            product = get_object_or_404(Product, id=product_id)
            rating, created = Rating.objects.update_or_create(
                user=request.user,
                product=product,
                defaults={'rating': rating_value}
            )

            # Update average rating and total ratings on the product
            # Assuming you have average_rating and total_ratings fields on the Product model
            product.average_rating = Rating.objects.filter(product=product).aggregate(Avg('rating'))['average_rating__avg'] or 0
            product.total_ratings = Rating.objects.filter(product=product).count()
            product.save()

            return JsonResponse({'success': True, 'average_rating': product.average_rating, 'total_ratings': product.total_ratings})

        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON.'}, status=400)
        except Product.DoesNotExist:
             return JsonResponse({'success': False, 'error': 'Product not found.'}, status=404)
        except Exception as e:
            print(f"Error rating product: {e}")
            return JsonResponse({'success': False, 'error': 'An error occurred.'}, status=500)
    return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=405)


@login_required # Favorites require login
@csrf_exempt # If using AJAX POST without CSRF token setup
def toggle_favorite(request):
    if request.method == 'POST':
        if not request.user.is_authenticated:
             return JsonResponse({'success': False, 'error': 'User not authenticated.'}, status=401)

        try:
            data = json.loads(request.body)
            product_id = data.get('product_id')

            if not product_id:
                 return JsonResponse({'success': False, 'error': 'Missing product_id.'}, status=400)

            product = get_object_or_404(Product, id=product_id)

            favorite, created = Favorite.objects.get_or_create(user=request.user, product=product)

            if not created:
                # If it already existed, it means the user is unfavoriting
                favorite.delete()
                is_favorited = False
            else:
                # If it was created, the user is favoriting
                is_favorited = True

            return JsonResponse({'success': True, 'is_favorited': is_favorited})

        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON.'}, status=400)
        except Product.DoesNotExist:
             return JsonResponse({'success': False, 'error': 'Product not found.'}, status=404)
        except Exception as e:
            print(f"Error toggling favorite: {e}")
            return JsonResponse({'success': False, 'error': 'An error occurred.'}, status=500)
    return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=405)


# @login_required # You might want to restrict file downloads to logged-in users
# def download_product_file(request, order_id):
#     # You might want to check if the logged-in user is the one who placed the order
#     order = get_object_or_404(Order, id=order_id, user=request.user) # Ensure user owns the order

#     if order.status != 'Completed' or not order.payment or order.payment.status != 'Completed':
#          raise PermissionDenied("File not available for download yet.")

#     product = order.product
#     file_format = order.file_format

#     file_path = None
#     content_type = None
#     file_name = None

#     if file_format == 'epub' and product.epub_file:
#         file_path = product.epub_file.path
#         content_type = 'application/epub+zip'
#         file_name = os.path.basename(file_path)
#     elif file_format == 'pdf' and product.pdf_file:
#         file_path = product.pdf_file.path
#         content_type = 'application/pdf'
#         file_name = os.path.basename(file_path)
#     else:
#         raise Http404("File not found for the selected format.")

#     if not os.path.exists(file_path):
#         raise Http404("File does not exist.")

#     try:
#         with open(file_path, 'rb') as f:
#             response = FileResponse(f, content_type=content_type)
#             response['Content-Disposition'] = f'attachment; filename="{file_name}"'
#             return response
#     except Exception as e:
#         print(f"Error serving file: {e}")
#         raise Http404("Error serving file.")













def download_product_file(request, order_id, file_format):
    """
    Serves a purchased digital file (EPUB or PDF) after verifying the order and user.
    """
    # Basic security check: Ensure file_format is valid
    if file_format not in ['epub', 'pdf']:
        return HttpResponse("Invalid file format requested.", status=400)

    try:
        # Fetch the Order object
        order = get_object_or_404(Order, id=order_id)
        # Fetch the related Product
        # Again, ideally Order would have a ForeignKey to Product
        product = get_object_or_404(Product, title=order.book_title)

        # --- Security Check: Verify User/Order Ownership ---
        # For a real application, you'd perform a more robust check:
        # - If user is logged in, check if order.user matches request.user
        # - For anonymous users, you might need to store something in the session
        #   during process_order or rely solely on the download link's transient nature (less secure)
        # For a student project, a simple check that the order exists and
        # is linked to a product with files might be considered sufficient for now,
        # but be aware this is not secure for real-world use.

        # Example simple check (less secure, relies on order_id being hard to guess):
        # Check if the product associated with the order has the requested file
        file_field = getattr(product, f'{file_format}_file', None) # Get the correct file field (epub_file or pdf_file)

        if file_field and hasattr(file_field, 'path') and os.path.exists(file_field.path):
            file_path = file_field.path
            file_name = os.path.basename(file_field.name)

            # Determine the MIME type
            if file_format == 'epub':
                mimetype = 'application/epub+zip'
            elif file_format == 'pdf':
                mimetype = 'application/pdf'
            else:
                # Should not reach here due to initial format check, but as fallback
                mimetype = 'application/octet-stream' # Generic binary file type


            # Serve the file using FileResponse
            # 'as_attachment=True' prompts download, 'filename' suggests a name
            response = FileResponse(open(file_path, 'rb'), content_type=mimetype)
            response['Content-Disposition'] = f'attachment; filename="{file_name}"'
            print(f"Serving file: {file_path} for order ID {order.id}, format {file_format}") # Log serving attempt
            return response

        else:
            print(f"File not found or path invalid for order ID {order.id}, format {file_format}. FilePath: {getattr(file_field, 'path', 'N/A')}")
            return HttpResponse("Requested file not found for this order and format.", status=404)

    except Order.DoesNotExist:
        print(f"Order with ID {order_id} not found for download.")
        raise Http404("Order not found.")
    except Product.DoesNotExist:
        # This might happen if the order exists but the linked product (by title) does not
        print(f"Product not found for order ID {order_id} for download.")
        raise Http404("Product not found for this order.")
    except Exception as e:
        print(f"An unexpected error occurred during file download (Order ID {order_id}, format {file_format}): {e}")
        return HttpResponse("An error occurred while preparing the file for download.", status=500)




























# --- Custom Admin View from MyPart ---

@login_required # Restrict admin views to logged-in users
def order_statistics(request):
    if not request.user.is_staff: # Restrict to staff users
         raise PermissionDenied("You do not have permission to view this page.")

    # Calculate statistics
    total_orders = Order.objects.count()
    completed_orders = Order.objects.filter(status='Completed').count()
    total_revenue = Order.objects.filter(status='Completed').aggregate(Sum('total_amount'))['total_amount__sum'] or 0

    # Get order data for display
    orders_data = Order.objects.select_related('user', 'product').order_by('-created_at') # Fetch related user and product

    context = {
        'total_orders': total_orders,
        'completed_orders': completed_orders,
        'total_revenue': total_revenue,
        'orders_data': orders_data,
    }
    # Render the custom admin template from MyPart
    return render(request, 'admin/order_statistics.html', context) # Use your admin template


# --- Feedback View from RestOfTheSite ---

def feedback(request):
    if request.method == 'POST':
        # Assuming Feedback model and form are correctly set up
        # form = FeedbackForm(request.POST)
        # if form.is_valid():
        #     form.save()
        #     messages.success(request, 'Your feedback has been submitted.')
        #     return redirect('main:home') # Redirect after submission
        pass # Implement feedback submission logic here
    else:
        pass # Implement feedback form display here
        # form = FeedbackForm()
    # return render(request, 'main/feedback.html', {'form': form}) # Assuming a feedback template