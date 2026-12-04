
import { Component, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';

interface Customer {
  customer_id?: number;
  customer_name: string;
  phone: string;
  email: string;
  address: string;
}

@Component({
  selector: 'app-customer',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './customer.component.html',
  styleUrl: './customer.component.css'
})
export class CustomerComponent implements OnInit {

  customerName = '';
  phone = '';
  email = '';
  address = '';

  customers: Customer[] = [];
  message = '';

  apiUrl = 'http://127.0.0.1:5000/customers';

  constructor(private http: HttpClient) {}

  ngOnInit(): void {
    this.loadCustomers();
  }

  loadCustomers(): void {
    this.http.get<Customer[]>(this.apiUrl).subscribe({
      next: (data) => {
        this.customers = data;
      },
      error: (error) => {
        console.error(error);
        this.message = 'Unable to load customers!';
      }
    });
  }

  saveCustomer(): void {

    if (!this.customerName.trim() || !this.phone.trim()) {
      this.message = 'Enter customer name and phone number!';
      return;
    }

    const customer: Customer = {
      customer_name: this.customerName.trim(),
      phone: this.phone.trim(),
      email: this.email.trim(),
      address: this.address.trim()
    };

    this.http.post<any>(this.apiUrl, customer).subscribe({
      next: (response) => {
        this.message = response.message || 'Customer saved successfully!';
        this.clearForm();
        this.loadCustomers();
      },
      error: (error) => {
        console.error(error);
        this.message = 'Customer saving failed!';
      }
    });
  }

  clearForm(): void {
    this.customerName = '';
    this.phone = '';
    this.email = '';
    this.address = '';
  }

  deleteCustomer(id?: number): void {

    if (id === undefined) {
      return;
    }

    if (!confirm('Are you sure you want to delete this customer?')) {
      return;
    }

    this.http.delete<any>(`${this.apiUrl}/${id}`).subscribe({
      next: (response) => {
        this.message = response.message || 'Customer deleted successfully!';
        this.loadCustomers();
      },
      error: (error) => {
        console.error(error);
        this.message = 'Customer deletion failed!';
      }
    });
  }

  get totalCustomers(): number {
    return this.customers.length;
  }

}
