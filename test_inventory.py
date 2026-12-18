#!/usr/bin/env python
import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'inventoryForm.settings')
django.setup()

from form.models import CPPhysicalInventory, CPPhysicalInventoryItem
from form.forms import CPPhysicalInventoryForm, CPPhysicalInventoryItemFormSet

def test_inventory_form():
    print("Testing inventory form...")
    
    # Test form creation
    form_data = {
        'date_of_count': '2026-02-20',
        'cp_name': 'Test CP',
        'district_name': 'Test District',
        'geo_coordinates': '12.3456, 45.6789',
        'name_of_counter': 'Test Counter',
        'cp_staff_name': 'Test Staff',
        'fdp_name': 'Test FDP',
        'type_of_fdp': 'Nutrition Site',
        'overall_remarks': 'Test remarks',
    }
    
    form = CPPhysicalInventoryForm(data=form_data)
    print(f"Main form valid: {form.is_valid()}")
    if not form.is_valid():
        print(f"Main form errors: {form.errors}")
        return
    
    # Test formset creation
    formset_data = {
        'form-TOTAL_FORMS': '2',
        'form-INITIAL_FORMS': '0',
        'form-MIN_NUM_FORMS': '0',
        'form-MAX_NUM_FORMS': '1000',
        'form-0-commodity': 'Sorghum',
        'form-0-number_of_units': '100',
        'form-0-unit_weight_kgs': '50',
        'form-0-batch': 'BATCH001',
        'form-0-tonnage_mt': '5.000',
        'form-0-bbd': '2026-12-31',
        'form-0-condition': 'Good',
        'form-0-remarks': 'Test item remarks',
        'form-1-commodity': 'Palses',
        'form-1-number_of_units': '50',
        'form-1-unit_weight_kgs': '25',
        'form-1-batch': 'BATCH002',
        'form-1-tonnage_mt': '1.250',
        'form-1-bbd': '2026-11-30',
        'form-1-condition': 'Good',
        'form-1-remarks': 'Test item remarks 2',
    }
    
    # Create formset with proper prefix
    formset = CPPhysicalInventoryItemFormSet(data=formset_data, prefix='form')
    print(f"Formset valid: {formset.is_valid()}")
    if not formset.is_valid():
        print(f"Formset errors:")
        for i, form in enumerate(formset):
            print(f"  Form {i}:")
            print(f"    Data: {form.data}")
            print(f"    Errors: {form.errors}")
            if hasattr(form, '_errors'):
                print(f"    All errors: {form._errors}")
        return
    
    print("Both form and formset are valid!")
    print("Form submission should work correctly.")

if __name__ == '__main__':
    test_inventory_form()
