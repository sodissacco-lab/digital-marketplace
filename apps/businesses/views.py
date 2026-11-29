from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from .models import Business, BusinessMembership, BusinessDocument, BusinessVerificationHistory, MembershipRole, MembershipStatus, BusinessStatus
from .serializers import BusinessSerializer, BusinessPublicSerializer, BusinessMembershipSerializer, BusinessDocumentSerializer
from .permissions import get_membership, can_manage_business, can_manage_staff, can_manage_listings
from apps.listings.models import Listing

User = get_user_model()

class BusinessViewSet(viewsets.ModelViewSet):
    queryset = Business.objects.all().select_related('district','town','owner').prefetch_related('memberships')
    def get_serializer_class(self):
        return BusinessPublicSerializer if self.action in ['list','retrieve'] else BusinessSerializer
    def get_permissions(self):
        if self.action in ['list','retrieve']: return [AllowAny()]
        return [IsAuthenticated()]
    def get_queryset(self):
        qs = super().get_queryset()
        if self.action == 'list':
            return qs.filter(is_active=True, status__in=[BusinessStatus.VERIFIED, BusinessStatus.PENDING, BusinessStatus.UNDER_REVIEW])
        return qs
    def perform_create(self, serializer):
        b = serializer.save(owner=self.request.user)
        BusinessMembership.objects.create(business=b, user=self.request.user, role=MembershipRole.OWNER, added_by=self.request.user)
    def perform_update(self, serializer):
        b = self.get_object()
        if not (can_manage_business(b, self.request.user) or self.request.user.is_staff):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('Not authorised to edit this business')
        serializer.save()

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def my(self, request):
        ids = BusinessMembership.objects.filter(user=request.user, status=MembershipStatus.ACTIVE).values_list('business_id', flat=True)
        qs = Business.objects.filter(id__in=ids)
        return Response(BusinessSerializer(qs, many=True, context={'request': request}).data)

    @action(detail=True, methods=['get','post'], permission_classes=[IsAuthenticated])
    def members(self, request, pk=None):
        b = self.get_object()
        if request.method == 'GET':
            if not get_membership(b, request.user) and not request.user.is_staff:
                return Response({'detail':'Not a member'}, status=403)
            return Response(BusinessMembershipSerializer(b.memberships.all(), many=True).data)
        # POST - add staff by email
        if not can_manage_staff(b, request.user): return Response({'detail':'Only owner/admin can add staff'}, status=403)
        email = request.data.get('email','').strip().lower()
        role = request.data.get('role', MembershipRole.VIEWER)
        if role == MembershipRole.OWNER: return Response({'detail':'Cannot add another owner via this endpoint. Use transfer.'}, status=400)
        try: user = User.objects.get(email=email)
        except User.DoesNotExist: return Response({'detail':'User with this email not found'}, status=404)
        m, created = BusinessMembership.objects.get_or_create(business=b, user=user, defaults={'role':role,'added_by':request.user})
        if not created:
            m.role=role; m.status=MembershipStatus.ACTIVE; m.save()
        return Response(BusinessMembershipSerializer(m).data, status=201 if created else 200)

    @action(detail=True, methods=['patch','delete'], url_path='members/(?P<member_id>[^/.]+)', permission_classes=[IsAuthenticated])
    def member_detail(self, request, pk=None, member_id=None):
        b = self.get_object()
        if not can_manage_staff(b, request.user): return Response({'detail':'Only owner/admin'}, status=403)
        try: m = b.memberships.get(id=member_id)
        except BusinessMembership.DoesNotExist: return Response({'detail':'Not found'}, status=404)
        if m.role == MembershipRole.OWNER: return Response({'detail':'Cannot change/remove owner'}, status=400)
        if request.method == 'PATCH':
            role = request.data.get('role'); st = request.data.get('status')
            if role and role != MembershipRole.OWNER: m.role = role
            if st: m.status = st
            m.save(); return Response(BusinessMembershipSerializer(m).data)
        m.status = MembershipStatus.REMOVED; m.save(); return Response(status=204)

    @action(detail=True, methods=['get','post'], permission_classes=[IsAuthenticated])
    def documents(self, request, pk=None):
        b = self.get_object()
        if not get_membership(b, request.user) and not request.user.is_staff:
            return Response({'detail':'Not authorised'}, status=403)
        if request.method == 'GET':
            return Response(BusinessDocumentSerializer(b.documents.all(), many=True, context={'request':request}).data)
        ser = BusinessDocumentSerializer(data=request.data, context={'request':request})
        ser.is_valid(raise_exception=True)
        ser.save(business=b, uploaded_by=request.user)
        return Response(ser.data, status=201)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def submit_verification(self, request, pk=None):
        b = self.get_object()
        if not can_manage_business(b, request.user): return Response({'detail':'Only owner/admin'}, status=403)
        if b.status not in [BusinessStatus.DRAFT, BusinessStatus.REJECTED]:
            return Response({'detail':f'Cannot submit from {b.status}'}, status=400)
        old=b.status; b.status=BusinessStatus.PENDING; b.save()
        BusinessVerificationHistory.objects.create(business=b, from_status=old, to_status=b.status, reason='Submitted for verification', decided_by=request.user)
        return Response({'status':b.status})

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def verify(self, request, pk=None):
        # Admin only - approve / reject / suspend
        if not request.user.is_staff: return Response({'detail':'Admin only'}, status=403)
        b = self.get_object(); action_name = request.data.get('action'); reason = request.data.get('reason','')
        mapping = {'approve': BusinessStatus.VERIFIED, 'reject': BusinessStatus.REJECTED, 'suspend': BusinessStatus.SUSPENDED, 'under_review': BusinessStatus.UNDER_REVIEW}
        if action_name not in mapping: return Response({'detail':'action must be approve/reject/suspend/under_review'}, status=400)
        old=b.status; b.status=mapping[action_name]; b.rejection_reason=reason if action_name=='reject' else ''
        if action_name=='approve': b.verified_at=timezone.now(); b.verified_by=request.user
        b.save()
        BusinessVerificationHistory.objects.create(business=b, from_status=old, to_status=b.status, reason=reason, decided_by=request.user)
        return Response({'status':b.status})

    @action(detail=True, methods=['get'], permission_classes=[AllowAny])
    def listings(self, request, pk=None):
        b = self.get_object()
        qs = Listing.objects.filter(business=b, status='approved').order_by('-created_at')[:50]
        from apps.listings.serializers import ListingSerializer
        return Response(ListingSerializer(qs, many=True, context={'request':request}).data)
