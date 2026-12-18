from django import forms
from django.forms import inlineformset_factory
from django.contrib.auth.forms import UserCreationForm
from .models import CPPhysicalInventory, CPPhysicalInventoryItem, User

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    staff_name = forms.CharField(max_length=255, required=True)
    group = forms.ChoiceField(choices=User.GROUP_CHOICES, required=True)
    
    class Meta:
        model = User
        fields = ('username', 'email', 'staff_name', 'group', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'staff_name': forms.TextInput(attrs={'class': 'form-control'}),
            'group': forms.Select(attrs={'class': 'form-select'}),
            'password1': forms.PasswordInput(attrs={'class': 'form-control'}),
            'password2': forms.PasswordInput(attrs={'class': 'form-control'}),
        }

class LoginForm(forms.Form):
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))

class UserApprovalForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['role', 'is_approved']
        widgets = {
            'role': forms.Select(attrs={'class': 'form-select'}),
            'is_approved': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'staff_name', 'group']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'staff_name': forms.TextInput(attrs={'class': 'form-control'}),
            'group': forms.Select(attrs={'class': 'form-select'}),
        }

class CPPhysicalInventoryForm(forms.ModelForm):
    class Meta:
        model = CPPhysicalInventory
        fields = [
            'date_of_count', 'cp_name', 'district_name', 'geo_coordinates',
            'name_of_counter', 'cp_staff_name', 'fdp_name', 'type_of_fdp',
            'overall_remarks'
        ]
        widgets = {
            'date_of_count': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'cp_name': forms.TextInput(attrs={'class': 'form-control'}),
            'district_name': forms.TextInput(attrs={'class': 'form-control'}),
            'geo_coordinates': forms.TextInput(attrs={'class': 'form-control'}),
            'name_of_counter': forms.TextInput(attrs={'class': 'form-control'}),
            'cp_staff_name': forms.TextInput(attrs={'class': 'form-control'}),
            'fdp_name': forms.TextInput(attrs={'class': 'form-control'}),
            'type_of_fdp': forms.Select(attrs={'class': 'form-select'}),
            'overall_remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

class CPPhysicalInventoryItemForm(forms.ModelForm):
    class Meta:
        model = CPPhysicalInventoryItem
        fields = ['commodity', 'number_of_units', 'unit_weight_kgs', 'batch', 'tonnage_mt', 'bbd', 'condition', 'remarks']
        widgets = {
            'commodity': forms.Select(attrs={'class': 'form-select'}),
            'number_of_units': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'unit_weight_kgs': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'step': '0.01'}),
            'batch': forms.TextInput(attrs={'class': 'form-control'}),
            'tonnage_mt': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001', 'readonly': True}),
            'bbd': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'condition': forms.Select(attrs={'class': 'form-select'}),
            'remarks': forms.TextInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make fields optional except commodity (to determine if row is used)
        self.fields['number_of_units'].required = False
        self.fields['unit_weight_kgs'].required = False
        self.fields['batch'].required = False
        self.fields['bbd'].required = False
        self.fields['condition'].required = False
        self.fields['remarks'].required = False

CPPhysicalInventoryItemFormSet = inlineformset_factory(
    CPPhysicalInventory,
    CPPhysicalInventoryItem,
    form=CPPhysicalInventoryItemForm,
    extra=6,
    can_delete=True
)
