from django.db import models

"""
        {
            "Id": "68a8af55f50d3894a108f2f6",
            "Descrizione": "ZEUS variegato ai tre cioccolati ",
            "PrezzoUnitario": 22.0,
            "PrezzoUnitarioLordo": 24.2,
            "ModalitaPrezzo": "NETTO",
            "CodiceArticolo": [
                {
                    "CodiceTipo": "",
                    "CodiceValore": ""
                }
            ],
            "IdRefCodiceIva": "5b3cdd89b30283d9e24148e2",
            "DescCodiceIva": "10%",
            "AliquotaCodiceIva": 10.0,
            "NaturaCodiceIva": null,
            "NormaCodiceIva": null,
            "IdRefUnitaMisura": null,
            "CodiceUnitaMisura": null,
            "DescUnitaMisura": null,
            "RowVersion": 4,
            "CodiceEsterno": null,
            "DataCreazione": "08/22/2025 19:56:37",
            "DataImportazione": "",
            "OrigineImportazione": null
        }
"""


class Product(models.Model):
    name = models.CharField(max_length=255, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    vat = models.DecimalField(max_digits=4, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.CharField(max_length=50)
    is_active = models.BooleanField(default=True)
