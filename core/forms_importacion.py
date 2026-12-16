from django import forms

from .models import Linea


class ImportacionPublicacionesForm(forms.Form):
    archivo_bib = forms.FileField(
        required=False,
        label='Archivo BibTeX (.bib)',
        help_text='Exportado de Google Scholar, Zotero, arXiv o revistas. Máximo 256 KB y 60 referencias.',
        widget=forms.ClearableFileInput(attrs={'accept': '.bib,text/plain'}),
    )
    doi = forms.CharField(
        required=False, max_length=250, label='O importar un DOI',
        help_text='Ejemplo: 10.48550/arXiv.2401.12345 o https://doi.org/10.1000/xyz',
        widget=forms.TextInput(attrs={'placeholder': '10.xxxx/identificador'}),
    )
    lineas = forms.ModelMultipleChoiceField(
        queryset=Linea.objects.none(), required=False,
        label='Líneas de investigación (opcional)',
        widget=forms.CheckboxSelectMultiple,
        help_text='Se asignarán a las publicaciones nuevas. Puedes ajustarlas después en cada registro.',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['lineas'].queryset = Linea.objects.order_by('orden', 'nombre')

    def clean(self):
        cleaned = super().clean()
        if bool(cleaned.get('archivo_bib')) == bool((cleaned.get('doi') or '').strip()):
            raise forms.ValidationError('Sube un archivo .bib O escribe un DOI, pero no ambos.')
        return cleaned
