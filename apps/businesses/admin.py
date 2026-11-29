from django.contrib import admin
from .models import Business, BusinessMembership, BusinessDocument, BusinessVerificationHistory

class MembershipInline(admin.TabularInline):
    model = BusinessMembership; extra = 0; autocomplete_fields = ['user']

class DocumentInline(admin.TabularInline):
    model = BusinessDocument; extra = 0

@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    list_display = ['name','business_type','status','district','owner','created_at']
    list_filter = ['business_type','status','district','is_active']
    search_fields = ['name','email','phone','registration_number']
    prepopulated_fields = {'slug': ('name',)}
    inlines = [MembershipInline, DocumentInline]
    readonly_fields = ['verified_at','verified_by','created_at','updated_at']

@admin.register(BusinessMembership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ['business','user','role','status','created_at']
    list_filter = ['role','status']; search_fields = ['user__email','business__name']

@admin.register(BusinessDocument)
class DocAdmin(admin.ModelAdmin):
    list_display = ['business','doc_type','uploaded_by','created_at']
    list_filter = ['doc_type']

@admin.register(BusinessVerificationHistory)
class HistAdmin(admin.ModelAdmin):
    list_display = ['business','from_status','to_status','decided_by','created_at']
    list_filter = ['to_status']
