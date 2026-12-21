"""Project API resources."""

from imazeo.resources.artifacts import ArtifactsResource
from imazeo.resources.barcodes import BarcodesResource
from imazeo.resources.context import ContextResource
from imazeo.resources.conversions import ConversionsResource
from imazeo.resources.credits import CreditsResource
from imazeo.resources.dynamic_codes import DynamicCodesResource
from imazeo.resources.html import HtmlResource
from imazeo.resources.images import ImagesResource
from imazeo.resources.operations import OperationsResource
from imazeo.resources.outputs import OutputsResource
from imazeo.resources.pdf import PdfResource
from imazeo.resources.qr import QrResource
from imazeo.resources.transforms import TransformsResource

__all__ = [
    "ArtifactsResource",
    "BarcodesResource",
    "ContextResource",
    "ConversionsResource",
    "CreditsResource",
    "DynamicCodesResource",
    "HtmlResource",
    "ImagesResource",
    "OperationsResource",
    "OutputsResource",
    "PdfResource",
    "QrResource",
    "TransformsResource",
]
