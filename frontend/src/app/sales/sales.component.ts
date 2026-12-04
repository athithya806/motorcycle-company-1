
import { Component, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';
import { DecimalPipe } from '@angular/common';

interface Customer {
  customer_id: number;
  customer_name: string;
  phone: string;
}

interface Bike {
  bike_id: number;
  brand: string;
  model: string;
  price: number;
  stock: number;
}

interface Sale {
  sale_id?: number;
  customer_id: number;
  customer_name?: string;
  bike_id: number;
  bike_name?: string;
  quantity: number;
  selling_price: number;
  total_amount: number;
}

@Component({
  selector: 'app-sales',
  standalone: true,
  imports: [FormsModule, DecimalPipe],
  templateUrl: './sales.component.html',
  styleUrl: './sales.component.css'
})
export class SalesComponent implements OnInit {

  apiUrl = 'http://127.0.0.1:5000';

  customers: Customer[] = [];
  bikes: Bike[] = [];
  sales: Sale[] = [];

  selectedCustomerId: number | null = null;
  selectedBikeId: number | null = null;

  quantity = 1;
  sellingPrice = 0;
  message = '';

  constructor(private http: HttpClient) {}

  ngOnInit(): void {
    this.loadCustomers();
    this.loadBikes();
    this.loadSales();
  }

  // LOAD CUSTOMER DETAILS
  loadCustomers(): void {
    this.http.get<Customer[]>(`${this.apiUrl}/customers`).subscribe({
      next: (data) => {
        this.customers = data;
      },
      error: (error) => {
        console.error(error);
        this.message = 'Unable to load customers!';
      }
    });
  }

  // LOAD BIKE DETAILS
  loadBikes(): void {
    this.http.get<Bike[]>(`${this.apiUrl}/bikes`).subscribe({
      next: (data) => {
        this.bikes = data;
      },
      error: (error) => {
        console.error(error);
        this.message = 'Unable to load bikes!';
      }
    });
  }

  // LOAD SALES HISTORY
  loadSales(): void {
    this.http.get<Sale[]>(`${this.apiUrl}/sales`).subscribe({
      next: (data) => {
        this.sales = data;
      },
      error: (error) => {
        console.error(error);
        this.message = 'Sales history is not available yet.';
      }
    });
  }

  // SELECT BIKE AND GET PRICE
  selectBike(): void {
    const bike = this.bikes.find(
      item => item.bike_id === Number(this.selectedBikeId)
    );

    this.sellingPrice = bike ? Number(bike.price) : 0;
  }

  // AUTOMATIC TOTAL
  get totalAmount(): number {
    return Number(this.quantity) * Number(this.sellingPrice);
  }

  // SAVE SALE
  saveSale(): void {

    if (this.selectedCustomerId === null ||
        this.selectedBikeId === null) {
      this.message = 'Please select customer and bike!';
      return;
    }

    if (this.quantity < 1 || this.sellingPrice <= 0) {
      this.message = 'Enter valid quantity and selling price!';
      return;
    }

    const selectedBike = this.bikes.find(
      bike => bike.bike_id === Number(this.selectedBikeId)
    );

    if (!selectedBike) {
      this.message = 'Selected bike not found!';
      return;
    }

    if (this.quantity > selectedBike.stock) {
      this.message = 'Insufficient bike stock!';
      return;
    }

    const sale: Sale = {
      customer_id: Number(this.selectedCustomerId),
      bike_id: Number(this.selectedBikeId),
      quantity: Number(this.quantity),
      selling_price: Number(this.sellingPrice),
      total_amount: this.totalAmount
    };

    this.http.post<any>(`${this.apiUrl}/sales`, sale).subscribe({
      next: (response) => {
        this.message = response.message || 'Sale saved successfully!';
        this.clearForm();
        this.loadSales();
        this.loadBikes();
      },
      error: (error) => {
        console.error(error);
        this.message = error.error?.message || 'Unable to save sale. Check Flask API.';
      }
    });
  }

  // CLEAR FORM
  clearForm(): void {
    this.selectedCustomerId = null;
    this.selectedBikeId = null;
    this.quantity = 1;
    this.sellingPrice = 0;
  }

  // DELETE SALE
  deleteSale(id?: number): void {

    if (id === undefined) {
      return;
    }

    if (!confirm('Are you sure you want to delete this sale?')) {
      return;
    }

    this.http.delete<any>(`${this.apiUrl}/sales/${id}`).subscribe({
      next: (response) => {
        this.message = response.message || 'Sale deleted successfully!';
        this.loadSales();
        this.loadBikes();
      },
      error: (error) => {
        console.error(error);
        this.message = 'Unable to delete sale!';
      }
    });
  }
}
