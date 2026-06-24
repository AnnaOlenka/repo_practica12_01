from django.contrib import admin
from django.utils.html import format_html
from .models import Categoria, Producto, Pedido, ItemPedido


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'slug', 'total_productos']
    search_fields = ['nombre']
    prepopulated_fields = {'slug': ('nombre',)}

    @admin.display(description='N° productos')
    def total_productos(self, obj):
        return obj.productos.count()


class ItemPedidoInline(admin.TabularInline):
    model = ItemPedido
    extra = 0
    readonly_fields = ['precio_unitario', 'subtotal_display']

    @admin.display(description='Subtotal')
    def subtotal_display(self, obj):
        return f'S/ {obj.subtotal():.2f}'


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'categoria', 'precio', 'precio_igv_display', 'stock', 'disponible', 'imagen_preview']
    list_filter = ['disponible', 'categoria']
    search_fields = ['nombre', 'descripcion']
    readonly_fields = ['creado', 'actualizado', 'imagen_preview']
    prepopulated_fields = {'slug': ('nombre',)}
    list_editable = ['disponible', 'stock']
    actions = ['marcar_no_disponible', 'marcar_disponible']

    @admin.display(description='Precio + IGV')
    def precio_igv_display(self, obj):
        return f'S/ {obj.precio_con_igv}'

    @admin.display(description='Imagen')
    def imagen_preview(self, obj):
        if obj.imagen:
            return format_html('<img src="{}" style="height:50px;border-radius:4px;">', obj.imagen.url)
        return '—'

    @admin.action(description='Marcar seleccionados como no disponibles')
    def marcar_no_disponible(self, request, queryset):
        updated = queryset.update(disponible=False)
        self.message_user(request, f'{updated} producto(s) marcado(s) como no disponibles.')

    @admin.action(description='Marcar seleccionados como disponibles')
    def marcar_disponible(self, request, queryset):
        updated = queryset.update(disponible=True)
        self.message_user(request, f'{updated} producto(s) marcado(s) como disponibles.')


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ['id', 'usuario', 'estado', 'total_display', 'creado']
    list_filter = ['estado', 'creado']
    search_fields = ['usuario__username', 'direccion']
    readonly_fields = ['creado', 'actualizado', 'total']
    inlines = [ItemPedidoInline]
    # Nunca exponer campos sensibles del usuario
    exclude = []

    @admin.display(description='Total')
    def total_display(self, obj):
        return f'S/ {obj.total:.2f}'
