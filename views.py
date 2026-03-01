import json
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Category, Product, Order, OrderItem

def index(request):
    return render(request, 'main/index.html' , )

def get_products(request):
    categories = Category.objects.all()
    data = []
    for cat in categories:
        products = cat.products.all()
        prod_list = []
        for p in products:
            prod_list.append({
                'id': p.id,
                'name': p.name,
                'description': p.description,
                'price': float(p.price),
                'image': p.image.url if p.image else '',
                'ingredients': p.ingredients,
            })
        data.append({
            'id': cat.id,
            'name': cat.name,
            'image': cat.image.url if cat.image else '',
            'products': prod_list
        })
    return JsonResponse({'categories': data})

def get_orders(request):
    orders = Order.objects.order_by('-created_at')
    data = []
    for order in orders:
        items = []
        for item in order.items.all():
            items.append({
                'id': item.product.id,
                'name': item.product.name,
                'price': float(item.price),
                'qty': item.quantity
            })
        data.append({
            'id': order.id,
            'orderId': f'ORD-{order.id}',
            'customer': order.customer_name,
            'phone': order.phone,
            'time': order.created_at.isoformat(),
            'status': order.status.lower(), # frontend expects lowercase: new, preparing, delivered
            'total': float(order.total_price),
            'orderType': order.order_type,
            'tableNum': order.table_number,
            'address': order.address,
            'delivery': 30000 if order.order_type == 'delivery' else 0,
            'foodTotal': float(order.total_price) - (30000 if order.order_type == 'delivery' else 0),
            'items': items,
            'viloyat': '', # Simplified for now
            'tuman': '',
        })
    return JsonResponse({'orders': data})

@csrf_exempt
def create_order(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            order = Order.objects.create(
                customer_name=data.get('customer_name'),
                phone=data.get('phone'),
                order_type=data.get('order_type'),
                table_number=data.get('table_number'),
                address=data.get('address'),
                total_price=data.get('total_price'),
                status='New'
            )
            
            items = data.get('items', [])
            for item in items:
                product = Product.objects.get(id=item['product_id'])
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=item['quantity'],
                    price=product.price  # snapshot price
                )
            
            return JsonResponse({'status': 'success', 'order_id': order.id})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)

@csrf_exempt
def update_order_status(request, order_id):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            status = data.get('status')
            # Frontend sends lowercase, model expects Title Case
            status_map = {
                'new': 'New',
                'preparing': 'Preparing',
                'delivered': 'Delivered'
            }
            db_status = status_map.get(status, status)
            
            order = Order.objects.get(id=order_id)
            if db_status in dict(Order.STATUS_CHOICES):
                order.status = db_status
                order.save()
                return JsonResponse({'status': 'success'})
            return JsonResponse({'status': 'error', 'message': 'Invalid status'}, status=400)
        except Order.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Order not found'}, status=404)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)
