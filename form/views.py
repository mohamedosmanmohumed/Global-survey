from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView
from django.db.models import Q
from django.http import JsonResponse, HttpResponse
from django.core.serializers.json import DjangoJSONEncoder
import json
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.lib import colors
import io
import datetime
from .forms import CPPhysicalInventoryForm, CPPhysicalInventoryItemFormSet, CustomUserCreationForm, LoginForm, UserApprovalForm, UserProfileForm
from .models import User, CPPhysicalInventory, CPPhysicalInventoryItem

def signup_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = 'pending'
            user.is_approved = False
            if request.user.is_authenticated and request.user.role == 'admin':
                user.created_by = request.user
            user.save()
            messages.success(request, 'Account created successfully! Please wait for admin approval.')
            return redirect('login')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'form/signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                if user.is_approved:
                    login(request, user)
                    return redirect('profile')
                else:
                    messages.error(request, 'Please wait until the admin approves your role.')
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = LoginForm()
    
    return render(request, 'form/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def profile_view(request):
    if request.user.role == 'staff':
        return redirect('staff_dashboard')
    elif request.user.role == 'admin':
        return redirect('admin_dashboard')
    else:
        return render(request, 'form/profile.html', {'user': request.user})

@login_required
def staff_dashboard(request):
    if request.user.role != 'staff':
        messages.error(request, 'Access denied. Staff role required.')
        return redirect('profile')
    
    # Get staff's own group members
    group_members = []
    if request.user.group:
        group_members = User.objects.filter(group=request.user.group, is_approved=True).exclude(id=request.user.id)
    
    context = {
        'user': request.user,
        'group_members': group_members,
        'group_name': request.user.get_group_display if request.user.group else None,
    }
    return render(request, 'form/staff_dashboard.html', context)

@login_required
def edit_profile_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=request.user)
    
    return render(request, 'form/edit_profile.html', {'form': form})

@login_required
def admin_dashboard(request):
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin role required.')
        return redirect('profile')
    
    users = User.objects.all()
    groups = User.GROUP_CHOICES
    
    group_filter = request.GET.get('group')
    if group_filter:
        users = users.filter(group=group_filter)
    
    # Handle inline approval/role updates
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        action = request.POST.get('action')
        
        if user_id and action:
            user = get_object_or_404(User, id=user_id)
            
            if action == 'approve':
                user.is_approved = True
                user.role = request.POST.get('role', 'staff')
                user.save()
                role_display = dict(User.ROLE_CHOICES).get(user.role, user.role)
                messages.success(request, f'User {user.username} has been approved and assigned role: {role_display}.')
            elif action == 'update_role':
                user.role = request.POST.get('role', 'staff')
                user.save()
                role_display = dict(User.ROLE_CHOICES).get(user.role, user.role)
                messages.success(request, f'User {user.username} role updated to: {role_display}.')
            elif action == 'toggle_approval':
                user.is_approved = not user.is_approved
                user.save()
                status = 'approved' if user.is_approved else 'unapproved'
                messages.success(request, f'User {user.username} has been {status}.')
        
        return redirect('admin_dashboard')
    
    # Calculate statistics
    total_users = User.objects.count()
    pending_users = User.objects.filter(is_approved=False).count()
    approved_users = User.objects.filter(is_approved=True).count()
    admin_users = User.objects.filter(role='admin').count()
    
    # Get inventory submissions grouped by groups
    inventory_by_groups = []
    for group_code, group_name in User.GROUP_CHOICES:
        group_users = User.objects.filter(group=group_code, is_approved=True)
        group_inventories = CPPhysicalInventory.objects.filter(
            created_by__group=group_code
        ).order_by('-created_at')
        
        inventory_by_groups.append({
            'group_code': group_code,
            'group_name': group_name,
            'users_count': group_users.count(),
            'inventories': group_inventories,
            'total_inventories': group_inventories.count(),
        })
    
    context = {
        'users': users,
        'groups': groups,
        'selected_group': group_filter,
        'total_users': total_users,
        'pending_users': pending_users,
        'approved_users': approved_users,
        'admin_users': admin_users,
        'inventory_by_groups': inventory_by_groups,
    }
    return render(request, 'form/admin_dashboard.html', context)

@login_required
def approve_user(request, user_id):
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin role required.')
        return redirect('profile')
    
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        form = UserApprovalForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, f'User {user.username} has been updated.')
            return redirect('admin_dashboard')
    else:
        form = UserApprovalForm(instance=user)
    
    return render(request, 'form/approve_user.html', {'form': form, 'target_user': user})

def cp_physical_inventory_view(request):
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to access the inventory form.')
        return redirect('login')
    
    if request.method == 'POST':
        form = CPPhysicalInventoryForm(request.POST)
        formset = CPPhysicalInventoryItemFormSet(request.POST, prefix='form')
        
        # Debug: Print formset data
        print(f"Formset data: {request.POST}")
        print(f"Formset valid: {formset.is_valid()}")
        print(f"Form valid: {form.is_valid()}")
        
        # Debug: Check what formset sees
        for key, value in request.POST.items():
            if key.startswith('form-'):
                print(f"  {key}: {value}")
        
        if form.is_valid() and formset.is_valid():
            inventory_instance = form.save(commit=False)
            # Associate the inventory with the current user
            inventory_instance.created_by = request.user
            
            # Auto-fill staff name if not provided
            if not inventory_instance.cp_staff_name and request.user.staff_name:
                inventory_instance.cp_staff_name = request.user.staff_name
            elif not inventory_instance.cp_staff_name and request.user.role == 'admin':
                # For admin users, use their username if staff name is not available
                inventory_instance.cp_staff_name = request.user.username
            
            inventory_instance.save()
            
            # Save formset instances with inventory relationship
            instances = formset.save(commit=False)
            items_saved = 0
            for instance in instances:
                # Only save if commodity is provided (indicates a filled row)
                if instance.commodity:
                    instance.inventory = inventory_instance
                    instance.save()
                    items_saved += 1
                else:
                    print(f"Skipping empty instance: {instance}")
            
            # Debug: Check how many items were saved
            print(f"Items saved: {items_saved}")
            print(f"Total instances: {len(instances)}")
            messages.success(request, f'Inventory for {inventory_instance.cp_name} submitted successfully! ({items_saved} items saved)')
            return redirect('cp_physical_inventory')
        else:
            messages.error(request, 'Please correct the errors below.')
            # Show main form errors
            if not form.is_valid():
                for field, errors in form.errors.items():
                    for error in errors:
                        messages.error(request, f'{field}: {error}')
            
            # Show formset errors
            if not formset.is_valid():
                for i, form in enumerate(formset):
                    if form.errors:
                        for field, errors in form.errors.items():
                            for error in errors:
                                messages.error(request, f'Item {i+1} - {field}: {error}')
    else:
        # Pre-fill form with user information
        form = CPPhysicalInventoryForm()
        formset = CPPhysicalInventoryItemFormSet(queryset=CPPhysicalInventoryItem.objects.none(), prefix='form')
        
        # Pre-fill staff name if available
        if request.user.staff_name:
            form.initial['cp_staff_name'] = request.user.staff_name

    context = {
        'form': form,
        'formset': formset,
        'user': request.user,
    }
    return render(request, 'form/cp_physical_inventory_new.html', context)

@login_required
def inventory_list_view(request):
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to view inventory list.')
        return redirect('login')
    
    # Get all inventory submissions
    if request.user.role == 'admin':
        # Admin can see all submissions
        inventories = CPPhysicalInventory.objects.all().order_by('-created_at')
    else:
        # Staff can see their own submissions and those from their group
        if request.user.group:
            inventories = CPPhysicalInventory.objects.filter(
                Q(created_by=request.user) | 
                Q(created_by__group=request.user.group)
            ).distinct().order_by('-created_at')
        else:
            inventories = CPPhysicalInventory.objects.filter(created_by=request.user).order_by('-created_at')
    
    context = {
        'inventories': inventories,
        'user': request.user,
        'is_admin': request.user.role == 'admin',
    }
    return render(request, 'form/inventory_list.html', context)

@login_required
def inventory_detail_api(request, inventory_id):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    
    try:
        inventory = get_object_or_404(CPPhysicalInventory, id=inventory_id)
        
        # Check permissions
        if request.user.role != 'admin':
            if inventory.created_by and inventory.created_by != request.user:
                if inventory.created_by.group != request.user.group:
                    return JsonResponse({'error': 'Access denied'}, status=403)
        
        # Get inventory items
        items = CPPhysicalInventoryItem.objects.filter(inventory=inventory)
        
        # Prepare data
        data = {
            'id': inventory.id,
            'cp_name': inventory.cp_name,
            'district_name': inventory.district_name,
            'geo_coordinates': inventory.geo_coordinates,
            'date_of_count': inventory.date_of_count.strftime('%Y-%m-%d'),
            'name_of_counter': inventory.name_of_counter,
            'cp_staff_name': inventory.cp_staff_name,
            'fdp_name': inventory.fdp_name,
            'type_of_fdp': inventory.type_of_fdp,
            'overall_remarks': inventory.overall_remarks,
            'submitter_name': inventory.get_submitter_name(),
            'created_at': inventory.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': inventory.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
            'items': [
                {
                    'commodity': item.commodity,
                    'number_of_units': item.number_of_units,
                    'unit_weight_kgs': item.unit_weight_kgs,
                    'batch': item.batch,
                    'tonnage_mt': item.tonnage_mt,
                    'bbd': item.bbd.strftime('%Y-%m-%d') if item.bbd else None,
                    'condition': item.condition,
                    'remarks': item.remarks,
                }
                for item in items
            ]
        }
        
        return JsonResponse(data)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def export_inventory_to_word(request, inventory_id):
    """Export inventory data as PDF document"""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    
    try:
        inventory = get_object_or_404(CPPhysicalInventory, id=inventory_id)
        
        # Check permissions
        if request.user.role != 'admin':
            if inventory.created_by and inventory.created_by != request.user:
                if inventory.created_by.group != request.user.group:
                    return JsonResponse({'error': 'Access denied'}, status=403)
        
        # Get inventory items
        items = CPPhysicalInventoryItem.objects.filter(inventory=inventory)
        
        # Create PDF buffer
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
        styles = getSampleStyleSheet()
        story = []
        
        # Custom styles
        title_style = styles['Title']
        title_style.textColor = colors.darkblue
        title_style.fontSize = 18
        
        heading_style = styles['Heading1']
        heading_style.textColor = colors.darkblue
        heading_style.fontSize = 14
        
        subheading_style = styles['Heading2']
        subheading_style.fontSize = 12
        
        normal_style = styles['Normal']
        normal_style.fontSize = 10
        
        # Title
        story.append(Paragraph("CP Physical Inventory Report", title_style))
        story.append(Spacer(1, 12))
        
        # CP Information Section
        story.append(Paragraph("CP Information", heading_style))
        story.append(Spacer(1, 6))
        
        # CP Details in organized format
        cp_data = [
            ['Field', 'Value'],
            ['CP Name', inventory.cp_name],
            ['District', inventory.district_name],
            ['Geo Coordinates', inventory.geo_coordinates],
            ['Date of Count', inventory.date_of_count.strftime('%Y-%m-%d')],
            ['Name of Counter', inventory.name_of_counter],
            ['CP Staff Name', inventory.cp_staff_name],
            ['FDP Name', inventory.fdp_name],
            ['Type of FDP', inventory.type_of_fdp],
        ]
        
        if inventory.overall_remarks:
            cp_data.append(['Overall Remarks', inventory.overall_remarks])
        
        cp_table = Table(cp_data, colWidths=[2*inch, 4*inch])
        cp_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(cp_table)
        story.append(Spacer(1, 12))
        
        # Submission Information Section
        story.append(Paragraph("Submission Information", heading_style))
        story.append(Spacer(1, 6))
        
        submission_data = [
            ['Field', 'Value'],
            ['Submitted By', inventory.get_submitter_name()],
            ['Submitted At', inventory.created_at.strftime('%Y-%m-%d %H:%M:%S')],
            ['Updated At', inventory.updated_at.strftime('%Y-%m-%d %H:%M:%S')],
        ]
        
        submission_table = Table(submission_data, colWidths=[2*inch, 4*inch])
        submission_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(submission_table)
        story.append(Spacer(1, 12))
        
        # Inventory Items Section
        story.append(Paragraph("Inventory Items", heading_style))
        story.append(Spacer(1, 6))
        
        if items.exists():
            # Create items table with proper formatting
            items_data = [['Commodity', 'Units', 'Weight (Kgs)', 'Batch', 'Tonnage MT', 'BBD', 'Condition', 'Remarks']]
            
            for item in items:
                items_data.append([
                    item.commodity,
                    str(item.number_of_units),
                    str(item.unit_weight_kgs),
                    item.batch or '',
                    str(item.tonnage_mt),
                    item.bbd.strftime('%Y-%m-%d') if item.bbd else '',
                    item.condition,
                    item.remarks or ''
                ])
            
            items_table = Table(items_data, colWidths=[1.2*inch, 0.8*inch, 0.8*inch, 1*inch, 0.8*inch, 1*inch, 1*inch, 1.5*inch])
            items_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            
            # Add condition color coding
            for i, item in enumerate(items):
                row_idx = i + 1
                if item.condition == 'Good':
                    items_table.setStyle(TableStyle([
                        ('TEXTCOLOR', (6, row_idx), (6, row_idx), colors.green),
                        ('FONTNAME', (6, row_idx), (6, row_idx), 'Helvetica-Bold'),
                    ]))
                elif item.condition == 'Damaged':
                    items_table.setStyle(TableStyle([
                        ('TEXTCOLOR', (6, row_idx), (6, row_idx), colors.orange),
                        ('FONTNAME', (6, row_idx), (6, row_idx), 'Helvetica-Bold'),
                    ]))
                elif item.condition in ['Infested', 'Expired']:
                    items_table.setStyle(TableStyle([
                        ('TEXTCOLOR', (6, row_idx), (6, row_idx), colors.red),
                        ('FONTNAME', (6, row_idx), (6, row_idx), 'Helvetica-Bold'),
                    ]))
            
            story.append(items_table)
        else:
            story.append(Paragraph("No inventory items found.", normal_style))
        
        # Add footer
        story.append(Spacer(1, 20))
        story.append(Paragraph(f"Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", normal_style))
        
        doc.build(story)
        
        # Create response
        buffer.seek(0)
        response = HttpResponse(buffer.read(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="inventory_{inventory.cp_name}_{inventory_id}.pdf"'
        return response
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
