from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin

from .models import Producto, Categoria, Pedido, ItemPedido
from .forms import RegistroForm, PedidoForm, BusquedaForm


# ---------------------------------------------------------------------------
# Catálogo
# ---------------------------------------------------------------------------

def catalogo(request):
    form = BusquedaForm(request.GET)
    productos = Producto.objects.filter(disponible=True).select_related('categoria')
    categorias = Categoria.objects.all()

    categoria_slug = request.GET.get('categoria')
    if categoria_slug:
        categoria = get_object_or_404(Categoria, slug=categoria_slug)
        productos = productos.filter(categoria=categoria)

    if form.is_valid():
        q = form.cleaned_data.get('q')
        if q:
            productos = productos.filter(nombre__icontains=q)

    return render(request, 'shop/catalogo.html', {
        'productos': productos,
        'categorias': categorias,
        'form': form,
    })


def detalle_producto(request, slug):
    producto = get_object_or_404(Producto, slug=slug, disponible=True)
    return render(request, 'shop/detalle_producto.html', {'producto': producto})


# ---------------------------------------------------------------------------
# Carrito (sesión)
# ---------------------------------------------------------------------------

def ver_carrito(request):
    carrito = request.session.get('carrito', {})
    items = []
    total = 0
    for producto_id, datos in carrito.items():
        try:
            producto = Producto.objects.get(pk=producto_id)
            subtotal = producto.precio * datos['cantidad']
            total += subtotal
            items.append({'producto': producto, 'cantidad': datos['cantidad'], 'subtotal': subtotal})
        except Producto.DoesNotExist:
            pass
    return render(request, 'shop/carrito.html', {'items': items, 'total': total})


def agregar_carrito(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id, disponible=True)
    carrito = request.session.get('carrito', {})
    key = str(producto_id)

    if key in carrito:
        if carrito[key]['cantidad'] < producto.stock:
            carrito[key]['cantidad'] += 1
    else:
        carrito[key] = {'cantidad': 1, 'nombre': producto.nombre}

    request.session['carrito'] = carrito
    request.session.modified = True
    messages.success(request, f'"{producto.nombre}" agregado al carrito.')
    return redirect('catalogo')


def quitar_carrito(request, producto_id):
    carrito = request.session.get('carrito', {})
    key = str(producto_id)
    if key in carrito:
        del carrito[key]
        request.session['carrito'] = carrito
        request.session.modified = True
    return redirect('ver_carrito')


# ---------------------------------------------------------------------------
# Checkout
# ---------------------------------------------------------------------------

@login_required
def checkout(request):
    carrito = request.session.get('carrito', {})
    if not carrito:
        messages.warning(request, 'Tu carrito está vacío.')
        return redirect('catalogo')

    if request.method == 'POST':
        form = PedidoForm(request.POST)
        if form.is_valid():
            pedido = form.save(commit=False)
            pedido.usuario = request.user
            pedido.save()

            total = 0
            for producto_id, datos in carrito.items():
                try:
                    producto = Producto.objects.get(pk=producto_id)
                    ItemPedido.objects.create(
                        pedido=pedido,
                        producto=producto,
                        cantidad=datos['cantidad'],
                        precio_unitario=producto.precio,
                    )
                    total += producto.precio * datos['cantidad']
                    producto.stock -= datos['cantidad']
                    producto.save(update_fields=['stock'])
                except Producto.DoesNotExist:
                    pass

            pedido.total = total
            pedido.save(update_fields=['total'])

            del request.session['carrito']
            request.session.modified = True

            messages.success(request, f'Pedido #{pedido.pk} realizado con éxito.')
            return redirect('mis_pedidos')
    else:
        form = PedidoForm()

    return render(request, 'shop/checkout.html', {'form': form, 'carrito': carrito})


# ---------------------------------------------------------------------------
# Mis pedidos
# ---------------------------------------------------------------------------

@login_required
def mis_pedidos(request):
    pedidos = Pedido.objects.filter(usuario=request.user).prefetch_related('items__producto')
    return render(request, 'shop/mis_pedidos.html', {'pedidos': pedidos})


# ---------------------------------------------------------------------------
# Panel de gestión (requiere permiso)
# ---------------------------------------------------------------------------

class GestionProductosView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    template_name = 'shop/gestion.html'
    permission_required = 'shop.change_producto'
    raise_exception = True

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['productos'] = Producto.objects.select_related('categoria').all()
        return ctx


# ---------------------------------------------------------------------------
# Autenticación
# ---------------------------------------------------------------------------

def registro(request):
    if request.user.is_authenticated:
        return redirect('catalogo')

    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            from django.contrib.auth.models import User
            user = User.objects.create_user(
                username=cd['username'],
                email=cd['email'],
                password=cd['password1'],
                first_name=cd['first_name'],
                last_name=cd['last_name'],
            )
            login(request, user)
            messages.success(request, f'Bienvenido, {user.first_name}.')
            return redirect('catalogo')
    else:
        form = RegistroForm()

    return render(request, 'shop/registro.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('catalogo')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            next_url = request.GET.get('next', 'catalogo')
            return redirect(next_url)
        else:
            messages.error(request, 'Usuario o contraseña incorrectos.')

    return render(request, 'shop/login.html')


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'Sesión cerrada correctamente.')
    return redirect('catalogo')
