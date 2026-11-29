from rest_framework import serializers
from .models import Business, BusinessMembership, BusinessDocument
from apps.listings.models import Listing

class BusinessPublicSerializer(serializers.ModelSerializer):
    listings_count = serializers.SerializerMethodField()
    class Meta:
        model = Business
        fields = ['id','name','slug','business_type','description','category','phone','whatsapp','email','website','facebook','instagram','tiktok','district','town','locality','physical_address','logo','banner','status','is_active','created_at','listings_count']
        read_only_fields = ['slug','status','created_at','listings_count']
    def get_listings_count(self, obj):
        return Listing.objects.filter(business=obj, status='approved').count()

class BusinessSerializer(BusinessPublicSerializer):
    class Meta(BusinessPublicSerializer.Meta):
        fields = BusinessPublicSerializer.Meta.fields + ['registration_number','rejection_reason','verified_at','owner']

class BusinessMembershipSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source='user.email', read_only=True)
    user_name = serializers.CharField(source='user.full_name', read_only=True)
    class Meta:
        model = BusinessMembership
        fields = ['id','business','user','user_email','user_name','role','status','added_by','created_at']
        read_only_fields = ['business','added_by','created_at']

class BusinessDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessDocument
        fields = ['id','business','doc_type','file','notes','uploaded_by','created_at']
        read_only_fields = ['business','uploaded_by','created_at']
