"""
DFA Data Pipeline Orchestrator
Coordinates the downloading and processing of DFA market statistics files.

This orchestrator:
1. Downloads latest Markedsstatistik files using main.py
2. Processes the downloaded files using map.py
3. Provides comprehensive logging and error handling
4. Manages the entire data pipeline workflow

Author: AI Assistant
Date: 2025-08-19
Version: 1.0
"""

import os
import sys
import time
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# Import our modules with fallback
try:
    from main import DFAMarketStatsDownloader
    print("✅ Using undetected-chromedriver version")
except ImportError as e:
    print(f"⚠️  undetected-chromedriver not available: {e}")
    try:
        from main_selenium import DFAMarketStatsDownloader
        print("✅ Using regular Selenium version")
    except ImportError as e2:
        print(f"❌ Both main.py versions failed: {e2}")
        raise ImportError("Could not import DFAMarketStatsDownloader from either main.py or main_selenium.py")

from map import DFAProcessor


class DFAOrchestrator:
    """Main orchestrator for DFA data pipeline"""
    
    def __init__(self, download_dir: str = "./dfa_downloads", output_dir: str = "./output_dfa"):
        self.download_dir = Path(download_dir)
        self.output_dir = Path(output_dir)
        self.log_file = "dfa_orchestrator.log"
        
        # Create directories
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        self.setup_logging()
        
        # Initialize components
        self.downloader = DFAMarketStatsDownloader(download_path=str(self.download_dir))
        self.processor = DFAProcessor()
        
        self.logger = logging.getLogger(__name__)
    
    def setup_logging(self):
        """Setup comprehensive logging"""
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        
        # Configure root logger
        logging.basicConfig(
            level=logging.INFO,
            format=log_format,
            handlers=[
                logging.FileHandler(self.log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        # Reduce selenium logging noise
        logging.getLogger('selenium').setLevel(logging.WARNING)
        logging.getLogger('urllib3').setLevel(logging.WARNING)
    
    def run_full_pipeline(self, max_files_to_process: int = 1) -> Dict:
        """Run the complete DFA data pipeline"""
        pipeline_start = datetime.now()
        
        self.logger.info("="*60)
        self.logger.info("🚀 STARTING DFA DATA PIPELINE")
        self.logger.info("="*60)
        self.logger.info(f"Download directory: {self.download_dir.absolute()}")
        self.logger.info(f"Output directory: {self.output_dir.absolute()}")
        self.logger.info(f"Max files to process: {max_files_to_process}")
        
        pipeline_result = {
            'start_time': pipeline_start,
            'download_phase': None,
            'processing_phase': None,
            'end_time': None,
            'total_duration': None,
            'status': 'running',
            'files_downloaded': [],
            'files_processed': [],
            'errors': []
        }
        
        try:
            # Phase 1: Download latest files
            self.logger.info("\n📥 PHASE 1: DOWNLOADING LATEST FILES")
            self.logger.info("-" * 40)
            
            download_result = self.run_download_phase()
            pipeline_result['download_phase'] = download_result
            
            if download_result['status'] != 'success':
                raise Exception(f"Download phase failed: {download_result.get('error', 'Unknown error')}")
            
            # Phase 2: Process downloaded files
            self.logger.info("\n📊 PHASE 2: PROCESSING DOWNLOADED FILES")
            self.logger.info("-" * 40)
            
            processing_result = self.run_processing_phase(max_files_to_process)
            pipeline_result['processing_phase'] = processing_result
            
            if processing_result['status'] != 'success':
                raise Exception(f"Processing phase failed: {processing_result.get('error', 'Unknown error')}")
            
            # Pipeline completed successfully
            pipeline_end = datetime.now()
            pipeline_result['end_time'] = pipeline_end
            pipeline_result['total_duration'] = (pipeline_end - pipeline_start).total_seconds()
            pipeline_result['status'] = 'success'
            
            self.logger.info("\n🎉 PIPELINE COMPLETED SUCCESSFULLY!")
            self.logger.info("=" * 60)
            
            # Print summary
            self.print_pipeline_summary(pipeline_result)
            
        except Exception as e:
            pipeline_end = datetime.now()
            pipeline_result['end_time'] = pipeline_end
            pipeline_result['total_duration'] = (pipeline_end - pipeline_start).total_seconds()
            pipeline_result['status'] = 'failed'
            pipeline_result['errors'].append(str(e))
            
            self.logger.error(f"\n❌ PIPELINE FAILED: {str(e)}")
            self.logger.error("=" * 60)
        
        return pipeline_result
    
    def run_download_phase(self) -> Dict:
        """Run the download phase"""
        download_start = datetime.now()
        
        try:
            # Count files before download
            files_before = list(self.download_dir.glob("*.xlsx"))
            self.logger.info(f"Files in download directory before: {len(files_before)}")
            
            # Run the downloader
            self.downloader.run()
            
            # Count files after download
            files_after = list(self.download_dir.glob("*.xlsx"))
            new_files = [f for f in files_after if f not in files_before]
            
            download_end = datetime.now()
            
            result = {
                'status': 'success',
                'start_time': download_start,
                'end_time': download_end,
                'duration': (download_end - download_start).total_seconds(),
                'files_before': len(files_before),
                'files_after': len(files_after),
                'new_files': [str(f.name) for f in new_files],
                'new_files_count': len(new_files)
            }
            
            if len(new_files) == 0:
                self.logger.warning("⚠️  No new files were downloaded")
            else:
                self.logger.info(f"✅ Successfully downloaded {len(new_files)} new file(s):")
                for file in new_files:
                    self.logger.info(f"   📄 {file.name}")
            
            return result
            
        except Exception as e:
            download_end = datetime.now()
            self.logger.error(f"❌ Download phase failed: {str(e)}")
            
            return {
                'status': 'failed',
                'start_time': download_start,
                'end_time': download_end,
                'duration': (download_end - download_start).total_seconds(),
                'error': str(e)
            }
    
    def run_processing_phase(self, max_files: int = 1) -> Dict:
        """Run the processing phase"""
        processing_start = datetime.now()
        
        try:
            # Process the downloaded files
            results = self.processor.process_directory(
                input_dir=self.download_dir,
                output_dir=self.output_dir,
                max_files=max_files
            )
            
            processing_end = datetime.now()
            
            # Analyze results
            successful_results = [r for r in results if r['status'] == 'success']
            failed_results = [r for r in results if r['status'] == 'error']
            
            result = {
                'status': 'success' if len(successful_results) > 0 else 'failed',
                'start_time': processing_start,
                'end_time': processing_end,
                'duration': (processing_end - processing_start).total_seconds(),
                'total_files_attempted': len(results),
                'successful_files': len(successful_results),
                'failed_files': len(failed_results),
                'results': results
            }
            
            # Log results
            self.logger.info(f"✅ Successfully processed {len(successful_results)} file(s)")
            self.logger.info(f"❌ Failed to process {len(failed_results)} file(s)")
            
            for success in successful_results:
                filename = Path(success['input_file']).name
                output_info = success['output_info']
                self.logger.info(f"   📄 {filename} → {output_info['total_timeseries']} timeseries")
            
            for failure in failed_results:
                filename = Path(failure['input_file']).name
                self.logger.error(f"   ❌ {filename}: {failure['error']}")
            
            return result
            
        except Exception as e:
            processing_end = datetime.now()
            self.logger.error(f"❌ Processing phase failed: {str(e)}")
            
            return {
                'status': 'failed',
                'start_time': processing_start,
                'end_time': processing_end,
                'duration': (processing_end - processing_start).total_seconds(),
                'error': str(e)
            }
    
    def print_pipeline_summary(self, result: Dict):
        """Print a comprehensive pipeline summary"""
        self.logger.info("\n📋 PIPELINE SUMMARY")
        self.logger.info("-" * 30)
        self.logger.info(f"Status: {result['status'].upper()}")
        self.logger.info(f"Total Duration: {result['total_duration']:.2f} seconds")
        
        if result['download_phase']:
            download = result['download_phase']
            self.logger.info(f"\n📥 Download Phase:")
            self.logger.info(f"   Duration: {download['duration']:.2f} seconds")
            self.logger.info(f"   New Files: {download.get('new_files_count', 0)}")
        
        if result['processing_phase']:
            processing = result['processing_phase']
            self.logger.info(f"\n📊 Processing Phase:")
            self.logger.info(f"   Duration: {processing['duration']:.2f} seconds")
            self.logger.info(f"   Files Processed: {processing['successful_files']}/{processing['total_files_attempted']}")
        
        if result['status'] == 'success':
            self.logger.info(f"\n🎯 Output Files:")
            if result['processing_phase'] and 'results' in result['processing_phase']:
                for res in result['processing_phase']['results']:
                    if res['status'] == 'success':
                        zip_file = Path(res['output_info']['zip_file']).name
                        self.logger.info(f"   📦 {zip_file}")
        
        self.logger.info(f"\n📁 Check output directory: {self.output_dir.absolute()}")
    
    def download_only(self) -> Dict:
        """Run only the download phase"""
        self.logger.info("🔄 Running download phase only...")
        return self.run_download_phase()
    
    def process_only(self, max_files: int = 1) -> Dict:
        """Run only the processing phase"""
        self.logger.info("🔄 Running processing phase only...")
        return self.run_processing_phase(max_files)
    
    def list_downloaded_files(self) -> List[Path]:
        """List all downloaded Excel files"""
        files = list(self.download_dir.glob("*.xlsx"))
        files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        return files
    
    def list_output_files(self) -> List[Path]:
        """List all output files"""
        files = list(self.output_dir.glob("*.zip"))
        files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        return files
    
    def clean_downloads(self, keep_latest: int = 3) -> int:
        """Clean old download files, keeping only the latest ones"""
        files = self.list_downloaded_files()
        
        if len(files) <= keep_latest:
            self.logger.info(f"No files to clean (have {len(files)}, keeping {keep_latest})")
            return 0
        
        files_to_remove = files[keep_latest:]
        
        for file_path in files_to_remove:
            try:
                file_path.unlink()
                self.logger.info(f"🗑️  Removed old file: {file_path.name}")
            except Exception as e:
                self.logger.error(f"Failed to remove {file_path.name}: {str(e)}")
        
        return len(files_to_remove)


def main():
    """Main entry point for the orchestrator"""
    import argparse
    
    parser = argparse.ArgumentParser(description="DFA Data Pipeline Orchestrator")
    parser.add_argument("--download-only", action="store_true", help="Run download phase only")
    parser.add_argument("--process-only", action="store_true", help="Run processing phase only")
    parser.add_argument("--max-files", type=int, default=1, help="Maximum files to process (default: 1)")
    parser.add_argument("--download-dir", default="./dfa_downloads", help="Download directory")
    parser.add_argument("--output-dir", default="./output_dfa", help="Output directory")
    parser.add_argument("--list-downloads", action="store_true", help="List downloaded files")
    parser.add_argument("--list-outputs", action="store_true", help="List output files")
    parser.add_argument("--clean", type=int, help="Clean old downloads, keep N latest files")
    
    args = parser.parse_args()
    
    # Create orchestrator
    orchestrator = DFAOrchestrator(
        download_dir=args.download_dir,
        output_dir=args.output_dir
    )
    
    try:
        if args.list_downloads:
            files = orchestrator.list_downloaded_files()
            print(f"\n📁 Downloaded files ({len(files)}):")
            for i, file_path in enumerate(files, 1):
                mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
                print(f"  {i}. {file_path.name} ({mtime.strftime('%Y-%m-%d %H:%M')})")
            
        elif args.list_outputs:
            files = orchestrator.list_output_files()
            print(f"\n📦 Output files ({len(files)}):")
            for i, file_path in enumerate(files, 1):
                mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
                size_mb = file_path.stat().st_size / (1024 * 1024)
                print(f"  {i}. {file_path.name} ({mtime.strftime('%Y-%m-%d %H:%M')}, {size_mb:.1f} MB)")
            
        elif args.clean:
            removed_count = orchestrator.clean_downloads(keep_latest=args.clean)
            print(f"🗑️  Cleaned {removed_count} old files")
            
        elif args.download_only:
            result = orchestrator.download_only()
            if result['status'] == 'success':
                print("✅ Download completed successfully")
            else:
                print(f"❌ Download failed: {result.get('error', 'Unknown error')}")
                sys.exit(1)
                
        elif args.process_only:
            result = orchestrator.process_only(max_files=args.max_files)
            if result['status'] == 'success':
                print("✅ Processing completed successfully")
            else:
                print(f"❌ Processing failed: {result.get('error', 'Unknown error')}")
                sys.exit(1)
                
        else:
            # Run full pipeline
            result = orchestrator.run_full_pipeline(max_files_to_process=args.max_files)
            
            if result['status'] == 'success':
                print("✅ Full pipeline completed successfully")
                sys.exit(0)
            else:
                print("❌ Pipeline failed")
                sys.exit(1)
                
    except KeyboardInterrupt:
        print("\n⚠️  Pipeline interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()