from app.tools.protein_properties import predict_protein_properties
from app.tools.uniprot import fetch_uniprot_entry
from app.tools.protein_structure import predict_protein_structure

TOOLS = [predict_protein_properties, fetch_uniprot_entry, predict_protein_structure]
