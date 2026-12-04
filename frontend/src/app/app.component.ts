import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';

import { SparePartsComponent } from './spare-parts/spare-parts.component';
import { CustomerComponent } from './customer/customer.component';
import { SalesComponent } from './sales/sales.component';
import { ServiceComponent } from './service/service.component';

interface Bike {
  bike_id?: number;
  brand: string;
  model: string;
  engine_cc: number;
  price: number;
  stock: number;
}

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    CustomerComponent,
    SalesComponent,
    ServiceComponent,
    SparePartsComponent
  ],
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.css']
})
export class AppComponent implements OnInit {

  apiUrl = 'http://127.0.0.1:5000/bikes';

  bikes: Bike[] = [];

  bikeBrand = '';
  bikeModel = '';
  engineCC: number | null = null;
  bikePrice: number | null = null;
  stockQuantity: number | null = null;

  message = '';

  constructor(private http: HttpClient) {}

  ngOnInit(): void {
    this.loadBikes();
  }

  loadBikes(): void {
    this.http.get<Bike[]>(this.apiUrl).subscribe({
      next: (data: Bike[]) => {
        this.bikes = data;
      },
      error: (error: any) => {
        console.error('Bike loading error:', error);
        this.message = 'Unable to load bike details.';
      }
    });
  }

  saveBike(): void {
    if (
      !this.bikeBrand.trim() ||
      !this.bikeModel.trim() ||
      this.engineCC === null ||
      this.engineCC <= 0 ||
      this.bikePrice === null ||
      this.bikePrice < 0 ||
      this.stockQuantity === null ||
      this.stockQuantity < 0
    ) {
      this.message = 'Please enter all bike details correctly.';
      return;
    }

    const bikeData = {
      brand: this.bikeBrand.trim(),
      model: this.bikeModel.trim(),
      engine_cc: Number(this.engineCC),
      price: Number(this.bikePrice),
      stock: Number(this.stockQuantity)
    };

    this.http.post<any>(this.apiUrl, bikeData).subscribe({
      next: (response: any) => {
        this.message = response.message || 'Bike saved successfully!';
        this.clearForm();
        this.loadBikes();
      },
      error: (error: any) => {
        console.error('Bike saving error:', error);
        this.message = error.error?.message || 'Bike saving failed. Check backend.';
      }
    });
  }

  clearForm(): void {
    this.bikeBrand = '';
    this.bikeModel = '';
    this.engineCC = null;
    this.bikePrice = null;
    this.stockQuantity = null;
  }

  deleteBike(id?: number): void {
    if (id === undefined) {
      return;
    }

    if (!confirm('Are you sure you want to delete this bike?')) {
      return;
    }

    this.http.delete<any>(`${this.apiUrl}/${id}`).subscribe({
      next: (response: any) => {
        this.message = response.message || 'Bike deleted successfully!';
        this.loadBikes();
      },
      error: (error: any) => {
        console.error('Bike deletion error:', error);
        this.message = 'Bike deletion failed.';
      }
    });
  }

  get totalBrands(): number {
    return new Set(this.bikes.map(bike => bike.brand)).size;
  }

  get totalBikes(): number {
    return this.bikes.length;
  }

  get totalStock(): number {
    return this.bikes.reduce(
      (total, bike) => total + Number(bike.stock || 0),
      0
    );
  }

  get totalValue(): number {
    return this.bikes.reduce(
      (total, bike) =>
        total + Number(bike.price || 0) * Number(bike.stock || 0),
      0
    );
  }
}
