from django.contrib import admin
from django.utils import timezone
from .models import Listing, ListingImage

class ListingImageInline(admin.TabularInline):
    model = ListingImage
    extra = 1

@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ("public_reference", "title", "seller", "category", "price", "status", "district", "is_featured", "created_at")
    list_filter = ("status", "listing_type", "condition", "category", "district", "is_featured")
    search_fields = ("title", "public_reference", "description", "seller__email")
    autocomplete_fields = ("seller", "category", "district", "town", "locality", "reviewed_by")
    inlines = [ListingImageInline]
    readonly_fields = ("public_reference", "views_count", "created_at", "updated_at")
    actions = ["approve", "reject", "suspend"]
    fieldsets = (
        ("Basic", {"fields": ("title", "description", "seller", "category", "listing_type", "condition", "quantity")}),
        ("Price", {"fields": ("price", "currency", "negotiable")}),
        ("Location", {"fields": ("district", "town", "locality", "location_text")}),
        ("Photos & Display", {"fields": ("is_featured", "views_count", "expires_at")}),
        ("Moderation", {"fields": ("status", "review_notes", "reviewed_by", "reviewed_at", "public_reference", "created_at", "updated_at")}),
    )
    @admin.action(description="Approve selected (Publish)")
    def approve(self, request, queryset):
        queryset.update(status="published", reviewed_by=request.user, reviewed_at=timezone.now(), review_notes="")
    @admin.action(description="Reject selected")
    def reject(self, request, queryset):
        queryset.update(status="rejected", reviewed_by=request.user, reviewed_at=timezone.now())
    @admin.action(description="Suspend selected")
    def suspend(self, request, queryset):
        queryset.update(status="suspended", reviewed_by=request.user, reviewed_at=timezone.now())

@admin.register(ListingImage)
class ListingImageAdmin(admin.ModelAdmin):
    list_display = ("listing", "is_primary", "sort_order", "created_at")
    list_filter = ("is_primary",)
    autocomplete_fields = ("listing",)
