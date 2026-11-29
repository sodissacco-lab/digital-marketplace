import secrets, string
from django.conf import settings
from django.db import models
from django.utils import timezone
from datetime import timedelta
from apps.categories.models import Category

def _gen_ref():
    alphabet = string.ascii_uppercase + string.digits
    return "ESK-" + "".join(secrets.choice(alphabet) for _ in range(6))

class Listing(models.Model):
    TYPES = [("sale", "For sale"), ("rent", "For rent"), ("lease", "For lease"), ("hire", "For hire"), ("service", "Service offered"), ("opportunity", "Business opportunity")]
    STATUSES = [("draft", "Draft"), ("pending", "Pending approval"), ("published", "Published"), ("rejected", "Rejected"), ("expired", "Expired"), ("sold", "Sold / unavailable"), ("suspended", "Suspended")]
    CONDITIONS = [("new", "New"), ("like_new", "Like New"), ("used_good", "Used - Good"), ("used_fair", "Used - Fair"), ("refurbished", "Refurbished"), ("not_applicable", "Not Applicable")]

    public_reference = models.CharField(max_length=24, unique=True, blank=True)
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="marketplace_listings")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="listings")
    listing_type = models.CharField(max_length=20, choices=TYPES)
    title = models.CharField(max_length=180)
    description = models.TextField()
    price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="UGX")
    negotiable = models.BooleanField(default=True)

    # Stage 3 - enhancements
    condition = models.CharField(max_length=20, choices=CONDITIONS, default="not_applicable")
    quantity = models.PositiveIntegerField(default=1)
    is_featured = models.BooleanField(default=False)
    views_count = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(null=True, blank=True)

    # Stage 3 - Uganda location (FK + free text kept for backward compat)
    district = models.ForeignKey("locations.District", on_delete=models.SET_NULL, null=True, blank=True, related_name="listings")
    town = models.ForeignKey("locations.Town", on_delete=models.SET_NULL, null=True, blank=True, related_name="listings")
    locality = models.ForeignKey("locations.Locality", on_delete=models.SET_NULL, null=True, blank=True, related_name="listings")
    location_text = models.CharField(max_length=180, blank=True)

    # Stage 3 - moderation
    status = models.CharField(max_length=20, choices=STATUSES, default="draft")
    review_notes = models.TextField(blank=True, help_text="Why rejected / suspended")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_listings")
    reviewed_at = models.DateTimeField(null=True, blank=True)

    business = models.ForeignKey('businesses.Business', on_delete=models.SET_NULL, null=True, blank=True, related_name='listings')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_listings')
    last_modified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='modified_listings')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "-created_at"]), models.Index(fields=["category", "status"])]

    def __str__(self):
        return self.title

    @property
    def main_photo(self):
        p = self.photos.filter(is_primary=True).first() or self.photos.first()
        return p.image.url if p and p.image else None

    def save(self, *args, **kwargs):
        if not self.public_reference:
            ref = _gen_ref()
            while Listing.objects.filter(public_reference=ref).exists():
                ref = _gen_ref()
            self.public_reference = ref
        if not self.expires_at and self.status == "published":
            self.expires_at = timezone.now() + timedelta(days=30)
        super().save(*args, **kwargs)

class ListingImage(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="listings/%Y/%m/")
    caption = models.CharField(max_length=180, blank=True)
    is_primary = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["sort_order", "id"]
    def __str__(self):
        return f"Photo for {self.listing.title}"
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_primary:
            ListingImage.objects.filter(listing=self.listing).exclude(pk=self.pk).update(is_primary=False)
