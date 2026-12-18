from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

class User(AbstractUser):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('staff', 'Staff'),
        ('pending', 'Pending'),
    ]
    
    GROUP_CHOICES = [
        ('maroodijeex', 'Maroodijeex'),
        ('awdal', 'Awdal'),
        ('saaxil', 'Saaxil'),
        ('sanaag', 'Sanaag'),
        ('togdheer', 'Togdheer'),
        ('sool', 'Sool'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='pending')
    group = models.CharField(max_length=20, choices=GROUP_CHOICES, blank=True, null=True)
    staff_name = models.CharField(max_length=255, blank=True, null=True)
    is_approved = models.BooleanField(default=False)
    created_by = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='created_users')
    
    def __str__(self):
        return f"{self.username} ({self.role})"

class CPPhysicalInventory(models.Model):
    NUTRITION_SITE = 'Nutrition Site'
    RELIEF_SITE = 'Relief Site'
    BOTH_SITES = 'Both Nutrition Site and Relief Site'
    
    SITE_TYPE_CHOICES = [
        (NUTRITION_SITE, 'Nutrition Site'),
        (RELIEF_SITE, 'Relief Site'),
        (BOTH_SITES, 'Both Nutrition Site and Relief Site'),
    ]

    date_of_count = models.DateField(verbose_name="Date of Count")
    cp_name = models.CharField(max_length=255, verbose_name="CP Name")
    district_name = models.CharField(max_length=255, verbose_name="District Name")
    geo_coordinates = models.CharField(max_length=255, verbose_name="Geo coordinates")
    
    name_of_counter = models.CharField(max_length=255, verbose_name="Name of Counter")
    cp_staff_name = models.CharField(max_length=255, verbose_name="CP Staff Name")
    fdp_name = models.CharField(max_length=255, verbose_name="FDP Name")
    type_of_fdp = models.CharField(max_length=50, choices=SITE_TYPE_CHOICES, verbose_name="Type of FDP")
    
    overall_remarks = models.TextField(blank=True, null=True, verbose_name="Remarks")
    
    # Add user tracking fields
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='inventory_submissions')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created At")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Updated At")

    def __str__(self):
        return f"{self.cp_name} - {self.date_of_count}"

    def get_submitter_name(self):
        if self.created_by:
            return self.created_by.staff_name or self.created_by.username
        return "Unknown"

class CPPhysicalInventoryItem(models.Model):
    COMMODITY_CHOICES = [
        ('Sorghum', 'Sorghum'),
        ('Palses', 'Palses'),
        ('Veg Oil', 'Veg Oil'),
        ('CSB++', 'CSB++ (Super Cereal)'),
        ('Plumpy Sup', 'Plumpy Sup'),
        ('Plumpy Doz', 'Plumpy Doz'),
    ]
    
    CONDITION_CHOICES = [
        ('Damaged', 'Damaged'),
        ('Good', 'Good'),
        ('Infested', 'Infested'),
        ('Expired', 'Expired'),
    ]

    inventory = models.ForeignKey(CPPhysicalInventory, related_name='items', on_delete=models.CASCADE)
    commodity = models.CharField(max_length=50, choices=COMMODITY_CHOICES)
    number_of_units = models.IntegerField(verbose_name="Number of Units (Bags / Cartons)")
    unit_weight_kgs = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Unit weight (Kgs)")
    batch = models.CharField(max_length=100)
    tonnage_mt = models.DecimalField(max_digits=10, decimal_places=3, verbose_name="Tonnage MT", blank=True, null=True, default=0)
    bbd = models.DateField(verbose_name="BBD")
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES)
    remarks = models.CharField(max_length=255, blank=True, null=True)

    def save(self, *args, **kwargs):
        # Auto-calculate Tonnage MT if not provided
        if self.number_of_units and self.unit_weight_kgs:
            # Formula: (Units * Weight) / 1000, rounded to 2 decimal places
            self.tonnage_mt = round((self.number_of_units * float(self.unit_weight_kgs)) / 1000.0, 2)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.commodity} - {self.inventory}"
