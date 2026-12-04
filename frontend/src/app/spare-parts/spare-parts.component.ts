
import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';

interface SparePart {
  part_id?: number;
  part_name: string;
  part_code: string;
  category: string;
  brand: string;
  purchase_price: number;
  selling_price: number;
  stock_quantity: number;
  minimum_stock: number;
  supplier_name: string;
}

@Component({
  selector: 'app-spare-parts',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './spare-parts.component.html',
  styleUrls: ['./spare-parts.component.css']
})
export class SparePartsComponent implements OnInit {

  apiUrl = 'http://127.0.0.1:5000/spare-parts';

  spareParts: SparePart[] = [];
  searchText = '';
  isEditing = false;
  editingId: number | null = null;
  message = '';
  errorMessage = '';
  loading = false;

  part: SparePart = this.emptyPart();

  constructor(private http: HttpClient) {}

  ngOnInit(): void {
    this.loadSpareParts();
  }

  emptyPart(): SparePart {
    return {
      part_name: '',
      part_code: '',
      category: '',
      brand: '',
      purchase_price: 0,
      selling_price: 0,
      stock_quantity: 0,
      minimum_stock: 5,
      supplier_name: ''
    };
  }

  loadSpareParts(): void {
    this.loading = true;

    this.http.get<SparePart[]>(this.apiUrl).subscribe({
      next: (data) => {
        this.spareParts = data;
        this.loading = false;
      },
      error: (error) => {
        console.error('Loading spare parts failed:', error);
        this.errorMessage = 'Unable to load spare parts. Check Flask server.';
        this.loading = false;
      }
    });
  }

  saveSparePart(): void {
    this.message = '';
    this.errorMessage = '';

    if (
      !this.part.part_name.trim() ||
      !this.part.part_code.trim() ||
      this.part.purchase_price < 0 ||
      this.part.selling_price < 0 ||
      this.part.stock_quantity < 0 ||
      this.part.minimum_stock < 0
    ) {
      this.errorMessage = 'Please enter valid part details.';
      return;
    }

    if (this.isEditing && this.editingId !== null) {
      this.http.put<SparePart>(
        `${this.apiUrl}/${this.editingId}`,
        this.part
      ).subscribe({
        next: () => {
          this.message = 'Spare part updated successfully!';
          this.resetForm();
          this.loadSpareParts();
        },
        error: (error) => {
          this.errorMessage =
            error.error?.error || 'Unable to update spare part.';
        }
      });
    } else {
      this.http.post<SparePart>(
        this.apiUrl,
        this.part
      ).subscribe({
        next: () => {
          this.message = 'Spare part added successfully!';
          this.resetForm();
          this.loadSpareParts();
        },
        error: (error) => {
          this.errorMessage =
            error.error?.error || 'Unable to add spare part. Check part code.';
        }
      });
    }
  }

  editSparePart(item: SparePart): void {
    this.part = { ...item };
    this.isEditing = true;
    this.editingId = item.part_id ?? null;
    this.message = '';
    this.errorMessage = '';
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  deleteSparePart(id?: number): void {
    if (id === undefined) {
      return;
    }

    if (!confirm('Are you sure you want to delete this spare part?')) {
      return;
    }

    this.http.delete(`${this.apiUrl}/${id}`).subscribe({
      next: () => {
        this.message = 'Spare part deleted successfully!';
        this.loadSpareParts();

        if (this.editingId === id) {
          this.resetForm();
        }
      },
      error: (error) => {
        this.errorMessage =
          error.error?.error || 'Unable to delete spare part.';
      }
    });
  }

  resetForm(): void {
    this.part = this.emptyPart();
    this.isEditing = false;
    this.editingId = null;
  }

  get filteredParts(): SparePart[] {
    const search = this.searchText.toLowerCase().trim();

    if (!search) {
      return this.spareParts;
    }

    return this.spareParts.filter(item =>
      item.part_name.toLowerCase().includes(search) ||
      item.part_code.toLowerCase().includes(search) ||
      item.category.toLowerCase().includes(search) ||
      item.brand.toLowerCase().includes(search)
    );
  }

  get totalStock(): number {
    return this.spareParts.reduce(
      (total, item) => total + Number(item.stock_quantity), 0
    );
  }

  get lowStockCount(): number {
    return this.spareParts.filter(
      item => Number(item.stock_quantity) <= Number(item.minimum_stock)
    ).length;
  }

  isLowStock(item: SparePart): boolean {
    return Number(item.stock_quantity) <= Number(item.minimum_stock);
  }
}
