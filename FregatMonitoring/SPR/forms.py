from django import forms
from .models import (
    Equipment,
    Locations,
    Nodes,
    Sections,
    ServiceRequest,
    Services,
)


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True

    def value_from_datadict(self, data, files, name):
        return files.getlist(name)


class MultipleFileField(forms.FileField):
    def clean(self, data, initial=None):
        if not data:
            return []
        if not isinstance(data, (list, tuple)):
            data = [data]
        return [forms.FileField.clean(self, upload, initial) for upload in data]


class NamedModelChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return obj.name


class NamedModelMultipleChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return obj.name


class ServiceRequestForm(forms.ModelForm):
    author = forms.CharField(
        label='Автор заявки',
        disabled=True,
        widget=forms.TextInput(attrs={'class': 'service-request-input'}),
    )
    location = NamedModelChoiceField(
        label='Участок',
        required=False,
        queryset=Locations.objects.using('SPR').all().order_by('name'),
        empty_label='Выберите участок',
        widget=forms.Select(attrs={'class': 'service-request-input', 'data-request-level': 'location'}),
    )
    equipment = NamedModelChoiceField(
        label='Оборудование',
        required=False,
        queryset=Equipment.objects.using('SPR').none(),
        empty_label='Выберите оборудование',
        widget=forms.Select(attrs={'class': 'service-request-input', 'data-request-level': 'equipment', 'disabled': True}),
    )
    section = NamedModelChoiceField(
        label='Раздел',
        required=False,
        queryset=Sections.objects.using('SPR').none(),
        empty_label='Выберите раздел',
        widget=forms.Select(attrs={'class': 'service-request-input', 'data-request-level': 'section', 'disabled': True}),
    )
    node = NamedModelChoiceField(
        label='Узел',
        required=False,
        queryset=Nodes.objects.using('SPR').none(),
        empty_label='Выберите узел',
        widget=forms.Select(attrs={'class': 'service-request-input', 'data-request-level': 'node', 'disabled': True}),
    )
    services = NamedModelMultipleChoiceField(
        label='Службы, которым адресована заявка',
        required=False,
        queryset=Services.objects.using('SPR').exclude(name__iexact='Дирекция').order_by('name'),
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'service-request-checkboxes'}),
    )
    process_stopped = forms.TypedChoiceField(
        label='Остановка техпроцесса',
        choices=(('', 'Укажите, остановлен ли техпроцесс'), ('yes', 'Да'), ('no', 'Нет')),
        coerce=lambda value: value == 'yes',
        widget=forms.Select(attrs={'class': 'service-request-input'}),
    )
    photos = MultipleFileField(
        label='Фотографии',
        required=False,
        widget=MultipleFileInput(attrs={'class': 'service-request-input', 'accept': 'image/*'}),
        help_text='Можно прикрепить несколько изображений.',
    )

    class Meta:
        model = ServiceRequest
        fields = (
            'author',
            'location',
            'equipment',
            'section',
            'node',
            'problem_description',
            'process_stopped',
            'services',
        )
        widgets = {
            'problem_description': forms.Textarea(
                attrs={
                    'class': 'service-request-input',
                    'rows': 5,
                    'placeholder': 'Опишите неисправность или проблему',
                }
            ),
        }
        labels = {
            'problem_description': 'Описание проблемы',
        }

    def __init__(self, *args, user=None, author_display=None, **kwargs):
        super().__init__(*args, **kwargs)
        if author_display:
            self.fields['author'].initial = author_display
        elif user is not None:
            self.fields['author'].initial = user.get_full_name() or user.get_username()

        location_id = self.data.get('location') if self.is_bound else None
        equipment_id = self.data.get('equipment') if self.is_bound else None
        section_id = self.data.get('section') if self.is_bound else None

        if location_id:
            self.fields['equipment'].queryset = Equipment.objects.using('SPR').filter(
                location_id=location_id
            ).order_by('name')
        if equipment_id:
            self.fields['section'].queryset = Sections.objects.using('SPR').filter(
                equipment_id=equipment_id
            ).order_by('name')
        if section_id:
            self.fields['node'].queryset = Nodes.objects.using('SPR').filter(
                section_id=section_id
            ).order_by('name')

    def clean_photos(self):
        photos = self.cleaned_data['photos']
        signatures = (
            b'\xff\xd8\xff',
            b'\x89PNG\r\n\x1a\n',
            b'GIF87a',
            b'GIF89a',
            b'BM',
            b'II*\x00',
            b'MM\x00*',
        )
        for photo in photos:
            photo.seek(0)
            header = photo.read(12)
            photo.seek(0)
            is_webp = header[:4] == b'RIFF' and header[8:12] == b'WEBP'
            is_heic = header[4:8] == b'ftyp' and header[8:12] in {
                b'heic',
                b'heix',
                b'mif1',
                b'msf1',
            }
            if not is_webp and not is_heic and not header.startswith(signatures):
                raise forms.ValidationError('Прикреплять можно только файлы изображений.')
        return photos

    def clean(self):
        cleaned_data = super().clean()
        location = cleaned_data.get('location')
        equipment = cleaned_data.get('equipment')
        section = cleaned_data.get('section')
        node = cleaned_data.get('node')

        if equipment and (not location or equipment.location_id != location.pk):
            self.add_error('equipment', 'Выберите оборудование, относящееся к указанному участку.')
        if section and (not equipment or section.equipment_id != equipment.pk):
            self.add_error('section', 'Выберите раздел, относящийся к указанному оборудованию.')
        if node and (not section or node.section_id != section.pk):
            self.add_error('node', 'Выберите узел, относящийся к указанному разделу.')

        return cleaned_data
