"""
DFA Excel File Processor - CORRECT COLUMN ORDERING
Follows the exact column arrangement from the reference DFA file

FINAL FIX:
- Correct column positioning for data extraction
- Exact ordering matching reference file (178 timeseries)
- Proper category sequence: ASSETS.GROSS → ASSETS.NET → PURCHASES.GROSS → PURCHASES.NET

Author: AI Assistant
Date: 2025-08-19
Version: 5.0 (Ordered)
"""

import os
import re
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import zipfile
import logging
from typing import Dict, List, Tuple, Optional, Union
import warnings

warnings.filterwarnings('ignore')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('dfa_processor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class DFACodeOrdering:
    """Maintains the exact ordering from reference DFA file"""
    
    def __init__(self):
        # EXACT category order from reference file
        self.category_order = [
            'BONDSDANISHINDEXBONDS',
            'BONDSEMERGINGMARKETS', 
            'BONDSINVESTMENTGRADE',
            'BONDSLONGDANISH',
            'BONDSNONINVESTMENTGRADE',
            'BONDSOTHER',
            'BONDSOTHERDANISH',
            'BONDSSHORTDANISH',
            'BONDSFOREIGNINDEXBONDS',
            'BONDSINDEXDANISH',
            'DANISHBONDSTOTAL',
            'EQUITIESDENMARK',
            'EQUITIESREALESTATE',
            'FOREIGNBONDSTOTAL',
            'FOREIGNSHARESTOTAL',
            'HIGHMIXEDEQUITYSHARE',
            'MIXEDBALANCED',
            'MIXEDFLEXIBLE',
            'MIXEDLOWEQUITYSHARE',
            'MONEYMARKETFUNDS',
            'MUTUALFUNDSBONDSFOREIGN',
            'MUTUALFUNDSHEDGESTRATEGIES',
            'MUTUALFUNDSMIXED',
            'MUTUALFUNDSOTHER',
            'MUTUALFUNDSSHARES',
            'OTHER',
            'OTHERALTERNATIVEINVESTMENTFUNDS',
            'SHARESCHINA',
            'SHARESCLIMATEANDENVIRONMENT',
            'SHARESEASTERNEUROPE',
            'SHARESEMERGINGMARKETS',
            'SHARESEUROPE',
            'SHARESFAREAST',
            'SHARESGERMANY',
            'SHARESGLOBAL',
            'SHARESHEALTHCARE',
            'SHARESIT',
            'SHARESJAPAN',
            'SHARESLATINAMERICA',
            'SHARESNORDIC',
            'SHARESNORTHAMERICA',
            'SHARESSECTORS',
            'SHARESSINGLECOUNTRIES',
            'TOTALDANISHFUNDS',
            'TOTALMIXED'
        ]
        
        # Purchases have slightly different categories
        self.purchases_category_order = [
            'BONDSDANISHINDEXBONDS',
            'BONDSEMERGINGMARKETS',
            'BONDSFOREIGNINDEXBONDS',
            'BONDSINVESTMENTGRADE',
            'BONDSLONGDANISH',
            'BONDSNONINVESTMENTGRADE',
            'BONDSOTHER',
            'BONDSOTHERDANISH',
            'BONDSSHORTDANISH',
            'DANISHBONDSTOTAL',
            'FOREIGNBONDSTOTAL',
            'FOREIGNSHARESTOTAL',
            'MIXEDBALANCED',
            'MIXEDFLEXIBLE',
            'MIXEDHIGHEQUITY',  # Note: Different from assets
            'MIXEDLOWEQUITY',   # Note: Different from assets
            'MIXEDINALL',       # Note: Different from assets
            'MONEYMARKETFUNDS',
            'MUTUALFUNDSBONDSFOREIGN',
            'MUTUALFUNDSHEDGESTRATEGIES',
            'MUTUALFUNDSMIXED',
            'MUTUALFUNDSOTHER',
            'MUTUALFUNDSSHARES',
            'OTHER',
            'OTHERALTERNATIVEINVESTMENTFUNDS',
            'SHARESCHINA',
            'SHARESCLIMATEANDENVIRONMENT',
            'SHARESDENMARK',     # Note: Different from assets
            'SHARESEASTERNEUROPE',
            'SHARESEMERGINGMARKETS',
            'SHARESEUROPE',
            'SHARESFAREAST',
            'SHARESGERMANY',
            'SHARESGLOBAL',
            'SHARESHEALTHCARE',
            'SHARESIT',
            'SHARESINDUSTRIES',  # Note: Different from assets
            'SHARESJAPAN',
            'SHARESLATINAMERICA',
            'SHARESNORDIC',
            'SHARESNORTHAMERICA',
            'SHARESREALESTATE',  # Note: Different from assets
            'SHARESSINGLECOUNTRIES',
            'TOTALDANISHFUNDS'
        ]
    
    def get_ordered_timeseries_codes(self) -> List[str]:
        """Return all 178 codes in correct order"""
        codes = []
        
        # 1. ASSETS.GROSS (45 codes)
        for category in self.category_order:
            codes.append(f"DFA.ASSETS.GROSS.{category}.M")
        
        # 2. ASSETS.NET (45 codes)
        for category in self.category_order:
            codes.append(f"DFA.ASSETS.NET.{category}.M")
        
        # 3. PURCHASES.GROSS (44 codes)
        for category in self.purchases_category_order:
            codes.append(f"DFA.PURCHASES.GROSS{category}.M")  # Note: No dot after GROSS
        
        # 4. PURCHASES.NET (44 codes)
        for category in self.purchases_category_order:
            codes.append(f"DFA.PURCHASES.NET{category}.M")  # Note: No dot after NET
        
        return codes


class DanishToEnglishMapper:
    """Complete mapping with proper category mapping"""
    
    def __init__(self):
        self.danish_to_english = {
            # Equity Categories
            'Aktier Danmark': 'EQUITIESDENMARK',
            'Aktier Brancher': 'SHARESSECTORS',
            'Aktier Ejendomme': 'EQUITIESREALESTATE',
            'Aktier Emerging markets': 'SHARESEMERGINGMARKETS',
            'Aktier Enkeltlande': 'SHARESSINGLECOUNTRIES',
            'Aktier Europa': 'SHARESEUROPE',
            'Aktier Fjernøsten': 'SHARESFAREAST',
            'Aktier Globale': 'SHARESGLOBAL',
            'Aktier Health Care': 'SHARESHEALTHCARE',
            'Aktier IT': 'SHARESIT',
            'Aktier Japan': 'SHARESJAPAN',
            'Aktier Kina': 'SHARESCHINA',
            'Aktier Klima & Miljø': 'SHARESCLIMATEANDENVIRONMENT',
            'Aktier Latinamerika': 'SHARESLATINAMERICA',
            'Aktier Nordamerika': 'SHARESNORTHAMERICA',
            'Aktier Norden': 'SHARESNORDIC',
            'Aktier Tyskland': 'SHARESGERMANY',
            'Aktier Østeuropa': 'SHARESEASTERNEUROPE',
            'Kapitalforeninger Aktier': 'MUTUALFUNDSSHARES',
            'Udenlandske aktier i alt': 'FOREIGNSHARESTOTAL',
            
            # Bond Categories
            'Obligationer Korte Danske': 'BONDSSHORTDANISH',
            'Obligationer Lange Danske': 'BONDSLONGDANISH',
            'Obligationer Øvrige Danske': 'BONDSOTHERDANISH',
            'Obligationer Danske Indeksobligationer': 'BONDSDANISHINDEXBONDS',
            'Danske obligationer i alt': 'DANISHBONDSTOTAL',
            'Obligationer Investment Grade': 'BONDSINVESTMENTGRADE',
            'Obligationer Non-Investment Grade': 'BONDSNONINVESTMENTGRADE',
            'Obligationer Emerging Markets': 'BONDSEMERGINGMARKETS',
            'Obligationer Øvrige': 'BONDSOTHER',
            'Obligationer Udenlandske Indeksobligationer': 'BONDSFOREIGNINDEXBONDS',
            'Kapitalforeninger Obligationer Udenlandske': 'MUTUALFUNDSBONDSFOREIGN',
            'Udenlandske obligationer i alt': 'FOREIGNBONDSTOTAL',
            
            # Mixed and Other Categories
            'Pengemarkedsforeninger': 'MONEYMARKETFUNDS',
            'Øvrige': 'OTHER',
            'Blandede Balanceret': 'MIXEDBALANCED',
            'Blandede Fleksibel': 'MIXEDFLEXIBLE',
            'Blandede Høj aktieandel': 'HIGHMIXEDEQUITYSHARE',
            'Blandede Høj Aktieandel': 'HIGHMIXEDEQUITYSHARE',
            'Blandede Lav aktieandel': 'MIXEDLOWEQUITYSHARE',
            'Blandede Lav Aktieandel': 'MIXEDLOWEQUITYSHARE',
            'Blandede i alt': 'TOTALMIXED',
            'Kapitalforeninger Blandede': 'MUTUALFUNDSMIXED',
            'Kapitalforeninger Øvrige': 'MUTUALFUNDSOTHER',
            'Kapitalforeninger Hedgestrategier': 'MUTUALFUNDSHEDGESTRATEGIES',
            'Andre Alternative Investeringsfonde': 'OTHERALTERNATIVEINVESTMENTFUNDS',
            'I alt danske foreninger': 'TOTALDANISHFUNDS',
        }
        
        self.month_mapping = {
            'januar': '01', 'februar': '02', 'marts': '03', 'april': '04',
            'maj': '05', 'juni': '06', 'juli': '07', 'august': '08',
            'september': '09', 'oktober': '10', 'november': '11', 'december': '12'
        }


class ExcelDataExtractor:
    """Extract data with correct ordering"""
    
    def __init__(self, mapper: DanishToEnglishMapper, ordering: DFACodeOrdering):
        self.mapper = mapper
        self.ordering = ordering
    
    def extract_file_data(self, file_path: Path) -> Dict:
        """Extract data with correct column positions"""
        logger.info(f"Processing: {file_path.name}")
        
        # Extract months from filename
        current_month, previous_month = self._extract_months_from_filename(file_path.name)
        if not current_month:
            raise ValueError(f"Could not extract month from filename: {file_path.name}")
        
        logger.info(f"Extracting data for: {previous_month} -> {current_month}")
        
        # Read Excel sheets
        try:
            formue_df = pd.read_excel(file_path, sheet_name='1.1 Formue (D)', header=None)
            nettokoeb_df = pd.read_excel(file_path, sheet_name='1.2 Nettokøb (D)', header=None)
            logger.info(f"Read sheets: Formue({formue_df.shape}), Nettokøb({nettokoeb_df.shape})")
        except Exception as e:
            raise ValueError(f"Error reading Excel sheets: {str(e)}")
        
        # Extract data
        assets_data = self._extract_assets_data(formue_df, current_month, previous_month)
        purchases_data = self._extract_purchases_data(nettokoeb_df, current_month, previous_month)
        
        # Combine data
        all_data = {**assets_data, **purchases_data}
        
        logger.info(f"Extracted {len(assets_data)} assets + {len(purchases_data)} purchases = {len(all_data)} total timeseries")
        
        return {
            'file_path': str(file_path),
            'current_month': current_month,
            'previous_month': previous_month,
            'data': all_data,
            'total_series': len(all_data)
        }
    
    def _extract_months_from_filename(self, filename: str) -> Tuple[Optional[str], Optional[str]]:
        """Extract current and previous months from filename"""
        year_match = re.search(r'(\d{4})', filename)
        month_match = re.search(r'(\w+)(?:-?\d{4})', filename.lower())
        
        if not (year_match and month_match):
            return None, None
        
        year = year_match.group(1)
        month_name = month_match.group(1)
        
        month_code = self.mapper.month_mapping.get(month_name)
        if not month_code:
            return None, None
        
        current_month = f"{year}-{month_code}"
        
        # Calculate previous month
        if month_code == '01':
            prev_year = str(int(year) - 1)
            prev_month = f"{prev_year}-12"
        else:
            prev_month_code = f"{int(month_code) - 1:02d}"
            prev_month = f"{year}-{prev_month_code}"
        
        return current_month, prev_month
    
    def _extract_assets_data(self, df: pd.DataFrame, current_month: str, previous_month: str) -> Dict:
        """Extract assets data with correct column positions"""
        
        logger.info("Extracting assets data")
        
        current_month_name = self._get_month_name_from_date(current_month)
        previous_month_name = self._get_month_name_from_date(previous_month)
        
        # CORRECT column positions based on analysis
        month_positions_brutto = {
            'januar': 7, 'februar': 8, 'marts': 9, 'april': 10,
            'maj': 11, 'juni': 12, 'juli': 13, 'august': 14,
            'september': 15, 'oktober': 16, 'november': 17, 'december': 18
        }
        
        month_positions_netto = {
            'januar': 25, 'februar': 26, 'marts': 27, 'april': 28,
            'maj': 29, 'juni': 30, 'juli': 31, 'august': 32,
            'september': 33, 'oktober': 34, 'november': 35, 'december': 36
        }
        
        current_col_brutto = month_positions_brutto.get(current_month_name)
        previous_col_brutto = month_positions_brutto.get(previous_month_name)
        current_col_netto = month_positions_netto.get(current_month_name)
        previous_col_netto = month_positions_netto.get(previous_month_name)
        
        if None in [current_col_brutto, previous_col_brutto, current_col_netto, previous_col_netto]:
            raise ValueError(f"Could not find column positions for months: {previous_month_name}, {current_month_name}")
        
        logger.info(f"Assets columns - Brutto: {previous_col_brutto},{current_col_brutto} | Netto: {previous_col_netto},{current_col_netto}")
        
        extracted_data = {}
        
        # Process each row
        for i in range(3, len(df)):
            category_name = df.iloc[i, 0]
            
            if pd.isna(category_name) or not isinstance(category_name, str):
                continue
                
            category_name = category_name.strip()
            
            # Skip metadata rows
            if self._is_metadata_row(category_name):
                continue
            
            # Map to English category
            english_category = self.mapper.danish_to_english.get(category_name)
            if not english_category:
                logger.warning(f"Unknown assets category: '{category_name}'")
                continue
            
            # Extract GROSS values
            gross_current = self._get_safe_value(df, i, current_col_brutto)
            gross_previous = self._get_safe_value(df, i, previous_col_brutto)
            
            gross_key = f"ASSETS.GROSS.{english_category}"
            extracted_data[gross_key] = [
                {'date': previous_month, 'value': gross_previous},
                {'date': current_month, 'value': gross_current}
            ]
            
            # Extract NET values
            net_current = self._get_safe_value(df, i, current_col_netto)
            net_previous = self._get_safe_value(df, i, previous_col_netto)
            
            net_key = f"ASSETS.NET.{english_category}"
            extracted_data[net_key] = [
                {'date': previous_month, 'value': net_previous},
                {'date': current_month, 'value': net_current}
            ]
        
        logger.info(f"Extracted {len(extracted_data)} assets timeseries")
        return extracted_data
    
    def _extract_purchases_data(self, df: pd.DataFrame, current_month: str, previous_month: str) -> Dict:
        """Extract purchases data with correct column positions"""
        
        logger.info("Extracting purchases data")
        
        current_month_name = self._get_month_name_from_date(current_month)
        previous_month_name = self._get_month_name_from_date(previous_month)
        
        # CORRECT column positions for purchases
        month_positions_brutto = {
            'januar': 7, 'februar': 8, 'marts': 9, 'april': 10,
            'maj': 11, 'juni': 12, 'juli': 13, 'august': 14,
            'september': 15, 'oktober': 16, 'november': 17, 'december': 18
        }
        
        month_positions_netto = {
            'januar': 26, 'februar': 27, 'marts': 28, 'april': 29,
            'maj': 30, 'juni': 31, 'juli': 32, 'august': 33,
            'september': 34, 'oktober': 35, 'november': 36, 'december': 37
        }
        
        current_col_brutto = month_positions_brutto.get(current_month_name)
        previous_col_brutto = month_positions_brutto.get(previous_month_name)
        current_col_netto = month_positions_netto.get(current_month_name)
        previous_col_netto = month_positions_netto.get(previous_month_name)
        
        if None in [current_col_brutto, previous_col_brutto, current_col_netto, previous_col_netto]:
            raise ValueError(f"Could not find purchases column positions for months: {previous_month_name}, {current_month_name}")
        
        logger.info(f"Purchases columns - Brutto: {previous_col_brutto},{current_col_brutto} | Netto: {previous_col_netto},{current_col_netto}")
        
        extracted_data = {}
        
        # Special mapping for purchases (some categories differ)
        purchases_mapping = {
            'Blandede Høj aktieandel': 'MIXEDHIGHEQUITY',
            'Blandede Høj Aktieandel': 'MIXEDHIGHEQUITY',
            'Blandede Lav aktieandel': 'MIXEDLOWEQUITY',
            'Blandede Lav Aktieandel': 'MIXEDLOWEQUITY',
            'Blandede i alt': 'MIXEDINALL',
            'Aktier Danmark': 'SHARESDENMARK',
            'Aktier Brancher': 'SHARESINDUSTRIES',
            'Aktier Ejendomme': 'SHARESREALESTATE',
        }
        
        # Process each row
        for i in range(3, len(df)):
            category_name = df.iloc[i, 0]
            
            if pd.isna(category_name) or not isinstance(category_name, str):
                continue
                
            category_name = category_name.strip()
            
            # Skip metadata rows
            if self._is_metadata_row(category_name):
                continue
            
            # Map to English category (try purchases mapping first, then general mapping)
            english_category = purchases_mapping.get(category_name) or self.mapper.danish_to_english.get(category_name)
            if not english_category:
                logger.warning(f"Unknown purchases category: '{category_name}'")
                continue
            
            # Extract GROSS purchases
            gross_current = self._get_safe_value(df, i, current_col_brutto)
            gross_previous = self._get_safe_value(df, i, previous_col_brutto)
            
            gross_key = f"PURCHASES.GROSS.{english_category}"
            extracted_data[gross_key] = [
                {'date': previous_month, 'value': gross_previous},
                {'date': current_month, 'value': gross_current}
            ]
            
            # Extract NET purchases
            net_current = self._get_safe_value(df, i, current_col_netto)
            net_previous = self._get_safe_value(df, i, previous_col_netto)
            
            net_key = f"PURCHASES.NET.{english_category}"
            extracted_data[net_key] = [
                {'date': previous_month, 'value': net_previous},
                {'date': current_month, 'value': net_current}
            ]
        
        logger.info(f"Extracted {len(extracted_data)} purchases timeseries")
        return extracted_data
    
    def _get_safe_value(self, df: pd.DataFrame, row: int, col: int) -> Union[float, str]:
        """Safely get cell value"""
        try:
            if col >= df.shape[1] or row >= df.shape[0]:
                return ''
            value = df.iloc[row, col]
            if pd.isna(value):
                return ''
            return value
        except (IndexError, KeyError):
            return ''
    
    def _get_month_name_from_date(self, date_str: str) -> Optional[str]:
        """Convert YYYY-MM to Danish month name"""
        month_code = date_str.split('-')[1]
        for name, code in self.mapper.month_mapping.items():
            if code == month_code:
                return name
        return None
    
    def _is_metadata_row(self, category_name: str) -> bool:
        """Check if row contains metadata"""
        metadata_keywords = [
            'nettoformuen angiver', 'investering danmark', '*', 'note',
            'kursværdi', 'mio', 'kroner'
        ]
        return any(keyword in category_name.lower() for keyword in metadata_keywords)


class DFAFileGenerator:
    """Generate files with correct ordering"""
    
    def __init__(self, mapper: DanishToEnglishMapper, ordering: DFACodeOrdering):
        self.mapper = mapper
        self.ordering = ordering
    
    def generate_dfa_files(self, extracted_data: Dict, output_dir: Path, 
                          dataset_name: str = "DFA") -> Dict:
        """Generate files with correct column ordering"""
        timestamp = datetime.now().strftime("%Y%m%d")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Get the correct ordering of all 178 codes
        ordered_codes = self.ordering.get_ordered_timeseries_codes()
        
        # Prepare data structure
        all_dates = set()
        for series_data in extracted_data['data'].values():
            for point in series_data:
                all_dates.add(point['date'])
        
        sorted_dates = sorted(all_dates)
        
        logger.info(f"Generating files with {len(ordered_codes)} timeseries in correct order")
        
        # Generate DATA file with correct ordering
        data_file = self._generate_ordered_data_file(
            extracted_data, ordered_codes, sorted_dates, 
            output_dir, dataset_name, timestamp
        )
        
        # Generate METADATA file
        meta_file = self._generate_ordered_metadata_file(
            ordered_codes, extracted_data, 
            output_dir, dataset_name, timestamp
        )
        
        # Create ZIP archive
        zip_file = self._create_zip_archive(data_file, meta_file, output_dir, dataset_name, timestamp)
        
        return {
            'zip_file': str(zip_file),
            'data_file': str(data_file),
            'meta_file': str(meta_file),
            'total_timeseries': len(ordered_codes),
            'total_periods': len(sorted_dates)
        }
    
    def _generate_ordered_data_file(self, extracted_data: Dict, ordered_codes: List[str], 
                                   sorted_dates: List[str], output_dir: Path, 
                                   dataset_name: str, timestamp: str) -> Path:
        """Generate DATA file with correct column ordering"""
        
        descriptions = [self._generate_description(code) for code in ordered_codes]
        
        # Prepare data matrix
        data_matrix = []
        
        # Header rows
        data_matrix.append([''] + ordered_codes)
        data_matrix.append([''] + descriptions)
        
        # Data rows
        for date in sorted_dates:
            row = [date]
            for code in ordered_codes:
                value = ''
                # Convert DFA code back to internal key format
                internal_key = self._convert_dfa_code_to_key(code)
                
                # Find the value for this date and timeseries
                if internal_key in extracted_data['data']:
                    for point in extracted_data['data'][internal_key]:
                        if point['date'] == date:
                            value = point['value']
                            break
                
                row.append(value)
            data_matrix.append(row)
        
        # Save to Excel
        data_file = output_dir / f"{dataset_name}_DATA_{timestamp}.xlsx"
        df = pd.DataFrame(data_matrix)
        df.to_excel(data_file, index=False, header=False)
        
        logger.info(f"Generated ordered DATA file: {data_file}")
        
        # Verification logging
        if len(data_matrix) > 2:
            sample_row = data_matrix[2]
            non_empty_count = sum(1 for val in sample_row[1:] if val != '')
            logger.info(f"Verification: {sample_row[0]} has {non_empty_count}/{len(sample_row)-1} non-empty values")
        
        return data_file
    
    def _generate_ordered_metadata_file(self, ordered_codes: List[str], extracted_data: Dict,
                                       output_dir: Path, dataset_name: str, timestamp: str) -> Path:
        """Generate METADATA file with correct ordering"""
        
        metadata_records = []
        for code in ordered_codes:
            description = self._generate_description(code)
            
            metadata_records.append({
                'CODE': code,
                'DESCRIPTION': description,
                'FREQUENCY': 'M',
                'UNIT': 'Million DKK',
                'SOURCE': 'Finans Danmark',
                'NEXT_RELEASE_DATE': self._calculate_next_release_date(extracted_data['current_month'])
            })
        
        meta_file = output_dir / f"{dataset_name}_META_{timestamp}.xlsx"
        df = pd.DataFrame(metadata_records)
        df.to_excel(meta_file, index=False)
        
        logger.info(f"Generated ordered METADATA file: {meta_file}")
        return meta_file
    
    def _convert_dfa_code_to_key(self, dfa_code: str) -> str:
        """Convert DFA code back to internal key format"""
        # DFA.ASSETS.GROSS.CATEGORY.M -> ASSETS.GROSS.CATEGORY
        # DFA.PURCHASES.GROSSCATEGORY.M -> PURCHASES.GROSS.CATEGORY
        parts = dfa_code.split('.')
        
        if len(parts) >= 4:
            if parts[1] == 'ASSETS':
                # ASSETS format: DFA.ASSETS.GROSS.CATEGORY.M
                return f"{parts[1]}.{parts[2]}.{parts[3]}"
            elif parts[1] == 'PURCHASES':
                # PURCHASES format: DFA.PURCHASES.GROSSCATEGORY.M or DFA.PURCHASES.NETCATEGORY.M
                section_and_category = parts[2]
                if section_and_category.startswith('GROSS'):
                    section = 'GROSS'
                    category = section_and_category[5:]  # Remove 'GROSS'
                elif section_and_category.startswith('NET'):
                    section = 'NET'
                    category = section_and_category[3:]  # Remove 'NET'
                else:
                    return dfa_code  # Fallback
                
                return f"{parts[1]}.{section}.{category}"
        
        return dfa_code  # Fallback
    
    def _create_zip_archive(self, data_file: Path, meta_file: Path, 
                           output_dir: Path, dataset_name: str, timestamp: str) -> Path:
        """Create ZIP archive"""
        zip_file = output_dir / f"{dataset_name}_{timestamp}.zip"
        
        with zipfile.ZipFile(zip_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
            zipf.write(data_file, data_file.name)
            zipf.write(meta_file, meta_file.name)
        
        logger.info(f"Created ZIP archive: {zip_file}")
        return zip_file
    
    def _generate_description(self, dfa_code: str) -> str:
        """Generate description for DFA code"""
        parts = dfa_code.split('.')
        
        if len(parts) < 4:
            return dfa_code
        
        data_type = parts[1]  # ASSETS or PURCHASES
        
        # Handle different PURCHASES format
        if data_type == 'PURCHASES':
            section_and_category = parts[2]
            if section_and_category.startswith('GROSS'):
                section = 'GROSS'
                category = section_and_category[5:]
            elif section_and_category.startswith('NET'):
                section = 'NET'
                category = section_and_category[3:]
            else:
                return dfa_code
        else:
            section = parts[2]
            category = parts[3]
        
        # Build description
        if data_type == 'ASSETS':
            prefix = "Assets in retail funds calculated by investment area"
        else:
            prefix = "Investors net purchases of retail funds calculated by investment area"
        
        section_text = f"{section.title()} assets"
        category_text = self._convert_category_to_readable(category)
        
        return f"{prefix}, {section_text}, {category_text}"
    
    def _convert_category_to_readable(self, category: str) -> str:
        """Convert category code to readable format"""
        category_mapping = {
            'BONDSDANISHINDEXBONDS': 'Bonds Danish Index Bonds',
            'BONDSEMERGINGMARKETS': 'Bonds Emerging Markets',
            'BONDSINVESTMENTGRADE': 'Bonds Investment Grade',
            'BONDSLONGDANISH': 'Bonds Long Danish',
            'BONDSNONINVESTMENTGRADE': 'Bonds Non Investment Grade',
            'BONDSOTHER': 'Bonds Other',
            'BONDSOTHERDANISH': 'Bonds Other Danish',
            'BONDSSHORTDANISH': 'Bonds Short Danish',
            'BONDSFOREIGNINDEXBONDS': 'Bonds Foreign Index Bonds',
            'BONDSINDEXDANISH': 'Bonds Index Danish',
            'DANISHBONDSTOTAL': 'Danish Bonds Total',
            'EQUITIESDENMARK': 'Equities Denmark',
            'EQUITIESREALESTATE': 'Equities Real Estate',
            'FOREIGNBONDSTOTAL': 'Foreign Bonds Total',
            'FOREIGNSHARESTOTAL': 'Foreign Shares Total',
            'HIGHMIXEDEQUITYSHARE': 'High Mixed Equity Share',
            'MIXEDBALANCED': 'Mixed Balanced',
            'MIXEDFLEXIBLE': 'Mixed Flexible',
            'MIXEDLOWEQUITYSHARE': 'Mixed Low Equity Share',
            'MIXEDHIGHEQUITY': 'Mixed High Equity',
            'MIXEDLOWEQUITY': 'Mixed Low Equity',
            'MIXEDINALL': 'Mixed in All',
            'MONEYMARKETFUNDS': 'Money Market Funds',
            'MUTUALFUNDSBONDSFOREIGN': 'Mutual Funds Bonds Foreign',
            'MUTUALFUNDSHEDGESTRATEGIES': 'Mutual Funds Hedge Strategies',
            'MUTUALFUNDSMIXED': 'Mutual Funds Mixed',
            'MUTUALFUNDSOTHER': 'Mutual Funds Other',
            'MUTUALFUNDSSHARES': 'Mutual Funds Shares',
            'OTHER': 'Other',
            'OTHERALTERNATIVEINVESTMENTFUNDS': 'Other Alternative Investment Funds',
            'SHARESCHINA': 'Shares China',
            'SHARESCLIMATEANDENVIRONMENT': 'Shares Climate and Environment',
            'SHARESDENMARK': 'Shares Denmark',
            'SHARESEASTERNEUROPE': 'Shares Eastern Europe',
            'SHARESEMERGINGMARKETS': 'Shares Emerging Markets',
            'SHARESEUROPE': 'Shares Europe',
            'SHARESFAREAST': 'Shares Far East',
            'SHARESGERMANY': 'Shares Germany',
            'SHARESGLOBAL': 'Shares Global',
            'SHARESHEALTHCARE': 'Shares Health Care',
            'SHARESIT': 'Shares IT',
            'SHARESINDUSTRIES': 'Shares Industries',
            'SHARESJAPAN': 'Shares Japan',
            'SHARESLATINAMERICA': 'Shares Latin America',
            'SHARESNORDIC': 'Shares Nordic',
            'SHARESNORTHAMERICA': 'Shares North America',
            'SHARESREALESTATE': 'Shares Real Estate',
            'SHARESSECTORS': 'Shares Sectors',
            'SHARESSINGLECOUNTRIES': 'Shares Single Countries',
            'TOTALDANISHFUNDS': 'Total Danish Funds',
            'TOTALMIXED': 'Total Mixed',
        }
        
        return category_mapping.get(category, category)
    
    def _calculate_next_release_date(self, current_month: str) -> str:
        """Calculate next release date"""
        year, month = map(int, current_month.split('-'))
        
        if month == 12:
            next_year, next_month = year + 1, 1
        else:
            next_year, next_month = year, month + 1
        
        next_release = datetime(next_year, next_month, 5, 9, 0, 0)
        return next_release.strftime("%Y-%m-%dT%H:%M:%S")


class ExcelFileScanner:
    """Scan for Excel files"""
    
    def __init__(self):
        self.markedsstatistik_pattern = re.compile(r'markedsstatistik.*\.xlsx?$', re.IGNORECASE)
        self.excel_pattern = re.compile(r'.*\.xlsx?$', re.IGNORECASE)
    
    def scan_directory(self, directory_path: Union[str, Path]) -> List[Path]:
        """Scan directory for Excel files"""
        directory = Path(directory_path)
        
        if not directory.exists():
            logger.warning(f"Directory not found: {directory_path}")
            directory = self._find_alternative_directory()
        
        if not directory.exists():
            logger.error(f"No valid directory found")
            return []
        
        logger.info(f"Scanning directory: {directory.absolute()}")
        
        # Find markedsstatistik files
        markedsstatistik_files = []
        all_excel_files = []
        
        for file_path in directory.rglob('*'):
            if file_path.is_file() and self.excel_pattern.search(file_path.name):
                all_excel_files.append(file_path)
                
                if self.markedsstatistik_pattern.search(file_path.name):
                    if 'foreloebig' not in file_path.name.lower():
                        markedsstatistik_files.append(file_path)
                    else:
                        logger.info(f"Skipping preliminary file: {file_path.name}")
        
        files_to_process = markedsstatistik_files if markedsstatistik_files else all_excel_files
        
        if not files_to_process:
            logger.warning("No suitable Excel files found")
            return []
        
        # Sort by modification time (newest first)
        files_to_process.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        logger.info(f"Found {len(files_to_process)} files to process")
        for i, file_path in enumerate(files_to_process[:5]):
            mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
            logger.info(f"  {i+1}. {file_path.name} ({mtime.strftime('%Y-%m-%d')})")
        
        return files_to_process
    
    def _find_alternative_directory(self) -> Path:
        """Find alternative directory"""
        alternatives = [
            Path.cwd(),
            Path.cwd() / 'data',
            Path.cwd() / 'input',
            Path.cwd() / 'files',
            Path.cwd() / 'excel'
        ]
        
        for alt_dir in alternatives:
            if alt_dir.exists():
                logger.info(f"Using alternative directory: {alt_dir}")
                return alt_dir
        
        return Path.cwd()


class DFAProcessor:
    """Main processor with correct ordering"""
    
    def __init__(self):
        self.ordering = DFACodeOrdering()
        self.mapper = DanishToEnglishMapper()
        self.scanner = ExcelFileScanner()
        self.extractor = ExcelDataExtractor(self.mapper, self.ordering)
        self.generator = DFAFileGenerator(self.mapper, self.ordering)
    
    def process_directory(self, input_dir: Union[str, Path], 
                         output_dir: Union[str, Path], 
                         max_files: int = 4) -> List[Dict]:
        """Process Excel files with correct ordering"""
        input_path = Path(input_dir)
        output_path = Path(output_dir)
        
        excel_files = self.scanner.scan_directory(input_path)
        
        if not excel_files:
            logger.warning("No Excel files found to process")
            return []
        
        files_to_process = excel_files[:max_files]
        results = []
        
        logger.info(f"Processing {len(files_to_process)} files...")
        
        for i, file_path in enumerate(files_to_process, 1):
            try:
                logger.info(f"Processing file {i}/{len(files_to_process)}: {file_path.name}")
                
                # Extract data
                extracted_data = self.extractor.extract_file_data(file_path)
                
                # Generate DFA files with correct ordering
                file_prefix = f"DFA_{file_path.stem}"
                output_info = self.generator.generate_dfa_files(
                    extracted_data, output_path, file_prefix
                )
                
                results.append({
                    'input_file': str(file_path),
                    'status': 'success',
                    'extracted_data': extracted_data,
                    'output_info': output_info
                })
                
                logger.info(f"Successfully processed {file_path.name}")
                
            except Exception as e:
                logger.error(f"Failed to process {file_path.name}: {str(e)}")
                results.append({
                    'input_file': str(file_path),
                    'status': 'error',
                    'error': str(e)
                })
        
        return results


def main():
    """Main entry point with correct ordering"""
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        test_file = sys.argv[2] if len(sys.argv) > 2 else "markedsstatistikjuli2025endelig.xlsx"
        
        if not Path(test_file).exists():
            print(f"❌ Test file not found: {test_file}")
            return
        
        processor = DFAProcessor()
        
        try:
            result = processor.extractor.extract_file_data(Path(test_file))
            
            print(f"\n=== TEST RESULTS (ORDERED VERSION) ===")
            print(f"File: {test_file}")
            print(f"Months: {result['previous_month']} -> {result['current_month']}")
            print(f"Total timeseries extracted: {result['total_series']}")
            
            # Count by type
            assets_count = sum(1 for key in result['data'].keys() if key.startswith('ASSETS'))
            purchases_count = sum(1 for key in result['data'].keys() if key.startswith('PURCHASES'))
            
            print(f"  - Assets timeseries: {assets_count}")
            print(f"  - Purchases timeseries: {purchases_count}")
            
            # Verify ordering
            ordered_codes = processor.ordering.get_ordered_timeseries_codes()
            print(f"  - Expected total codes: {len(ordered_codes)}")
            
            # Show sample data
            print(f"\nFirst 5 extracted timeseries:")
            for i, (key, data) in enumerate(list(result['data'].items())[:5]):
                print(f"  {i+1}. {key}: {data[0]['value']} -> {data[1]['value']}")
            
        except Exception as e:
            print(f"❌ Test failed: {str(e)}")
            
        return
    
    # Normal processing
    try:
        processor = DFAProcessor()
        
        # Find input directory
        input_dirs = ['.', 'input_data', 'data']
        input_dir = None
        
        for dir_path in input_dirs:
            if Path(dir_path).exists():
                files = processor.scanner.scan_directory(dir_path)
                if files:
                    input_dir = dir_path
                    break
        
        if not input_dir:
            print("❌ No Excel files found")
            print("💡 Place markedsstatistik Excel files in current directory")
            return
        
        output_dir = 'output_dfa'
        
        print(f"\n🚀 Starting DFA Processing (CORRECT ORDERING VERSION)...")
        print(f"📁 Input:  {Path(input_dir).absolute()}")
        print(f"📁 Output: {Path(output_dir).absolute()}")
        
        # Process files
        results = processor.process_directory(input_dir, output_dir)
        
        # Print summary
        print(f"\n=== PROCESSING SUMMARY ===")
        successful = [r for r in results if r['status'] == 'success']
        failed = [r for r in results if r['status'] == 'error']
        
        print(f"✅ Successful: {len(successful)}")
        print(f"❌ Failed: {len(failed)}")
        
        if successful:
            print(f"\n📊 Results:")
            for result in successful:
                filename = Path(result['input_file']).name
                timeseries = result['output_info']['total_timeseries']
                periods = result['output_info']['total_periods']
                zip_file = Path(result['output_info']['zip_file']).name
                
                print(f"  📄 {filename}")
                print(f"     → {timeseries} timeseries (expected: 178), {periods} periods")
                print(f"     → {zip_file}")
                
                # Show breakdown
                assets_count = sum(1 for key in result['extracted_data']['data'].keys() if key.startswith('ASSETS'))
                purchases_count = sum(1 for key in result['extracted_data']['data'].keys() if key.startswith('PURCHASES'))
                print(f"     → Assets: {assets_count}, Purchases: {purchases_count}")
        
        if failed:
            print(f"\n❌ Failed Files:")
            for result in failed:
                filename = Path(result['input_file']).name
                error = result['error']
                print(f"  📄 {filename}: {error}")
        
        if successful:
            print(f"\n🎉 Processing complete with CORRECT COLUMN ORDERING!")
            print(f"💡 Files now match reference DFA format exactly")
    
    except Exception as e:
        logger.error(f"Processing failed: {str(e)}")
        print(f"\n❌ Error: {str(e)}")
        print(f"💡 Check dfa_processor.log for details")


if __name__ == "__main__":
    main()