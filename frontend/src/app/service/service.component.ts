
import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';

// =====================================
// CUSTOMER INTERFACE
// =====================================

interface Customer {
  customer_id: number;
  customer_name: string;
  phone?: string;
}

// =====================================
// BIKE INTERFACE
// =====================================

interface Bike {
  bike_id: number;
  brand: string;
  model: string;
  engine_cc?: number;
  price?: number;
}

// =====================================
// SERVICE INTERFACE
// =====================================

interface ServiceRecord {
  service_id: number;
  customer_id: number;
  bike_id: number;

  customer_name: string;
  brand: string;
  model: string;

  vehicle_number: string;
  service_date: string;
  service_type: string;
  problem_description: string;
  service_charge: number;
  service_status: string;
}

// =====================================
// SERVICE COMPONENT
// =====================================

@Component({
  selector: 'app-service',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule
  ],
  templateUrl: './service.component.html',
  styleUrls: ['./service.component.css']
})

export class ServiceComponent implements OnInit {

  // =====================================
  // BACKEND API URL
  // =====================================

  private apiUrl = 'http://127.0.0.1:5000';

  // =====================================
  // DATA ARRAYS
  // =====================================

  customers: Customer[] = [];
  bikes: Bike[] = [];
  services: ServiceRecord[] = [];

  // =====================================
  // SERVICE FORM
  // =====================================

  form = {
    customer_id: null as number | null,
    bike_id: null as number | null,
    vehicle_number: '',
    service_date: this.getTodayDate(),
    service_type: '',
    service_charge: 0,
    service_status: 'Pending',
    problem_description: ''
  };

  // =====================================
  // DASHBOARD VALUES
  // =====================================

  totalServices = 0;
  pendingServices = 0;
  completedServices = 0;
  serviceRevenue = 0;

  // =====================================
  // MESSAGE VARIABLES
  // =====================================

  saving = false;

  successMessage = '';
  errorMessage = '';

  // =====================================
  // CONSTRUCTOR
  // =====================================

  constructor(private http: HttpClient) {}

  // =====================================
  // PAGE INITIALIZATION
  // =====================================

  ngOnInit(): void {
    this.loadCustomers();
    this.loadBikes();
    this.loadServices();
  }

  // =====================================
  // TODAY DATE
  // =====================================

  getTodayDate(): string {
    const today = new Date();

    const year = today.getFullYear();
    const month = String(today.getMonth() + 1).padStart(2, '0');
    const day = String(today.getDate()).padStart(2, '0');

    return `${year}-${month}-${day}`;
  }

  // =====================================
  // LOAD CUSTOMERS
  // =====================================

  loadCustomers(): void {

    this.http.get<Customer[]>(`${this.apiUrl}/customers`)
      .subscribe({

        next: (data) => {
          this.customers = data;
          console.log('Customers loaded:', data);
        },

        error: (error) => {
          console.error('Customer loading error:', error);
          this.errorMessage = 'Unable to load customers.';
        }

      });

  }

  // =====================================
  // LOAD MOTORCYCLES
  // =====================================

  loadBikes(): void {

    this.http.get<Bike[]>(`${this.apiUrl}/bikes`)
      .subscribe({

        next: (data) => {
          this.bikes = data;
          console.log('Motorcycles loaded:', data);
        },

        error: (error) => {
          console.error('Bike loading error:', error);
          this.errorMessage = 'Unable to load motorcycles.';
        }

      });

  }

  // =====================================
  // LOAD SERVICE HISTORY
  // =====================================

  loadServices(): void {

    this.http.get<ServiceRecord[]>(`${this.apiUrl}/services`)
      .subscribe({

        next: (data) => {

          this.services = data || [];

          this.calculateDashboard();

          console.log('Services loaded:', data);

        },

        error: (error) => {

          console.error('Service loading error:', error);

          this.errorMessage = 'Unable to load service history.';

        }

      });

  }

  // =====================================
  // CALCULATE DASHBOARD
  // =====================================

  calculateDashboard(): void {

    this.totalServices = this.services.length;

    this.pendingServices = this.services.filter(
      service => service.service_status === 'Pending'
    ).length;

    this.completedServices = this.services.filter(
      service => service.service_status === 'Completed'
    ).length;

    this.serviceRevenue = this.services
      .filter(service => service.service_status === 'Completed')
      .reduce(
        (total, service) => total + Number(service.service_charge || 0),
        0
      );

  }

  // =====================================
  // SAVE NEW SERVICE
  // =====================================

  saveService(): void {

    this.successMessage = '';
    this.errorMessage = '';

    // Validate customer
    if (!this.form.customer_id) {
      this.errorMessage = 'Please select a customer.';
      return;
    }

    // Validate motorcycle
    if (!this.form.bike_id) {
      this.errorMessage = 'Please select a motorcycle.';
      return;
    }

    // Validate vehicle number
    if (!this.form.vehicle_number.trim()) {
      this.errorMessage = 'Please enter vehicle number.';
      return;
    }

    // Validate service type
    if (!this.form.service_type) {
      this.errorMessage = 'Please select service type.';
      return;
    }

    // Validate service charge
    if (
      this.form.service_charge === null ||
      this.form.service_charge < 0
    ) {
      this.errorMessage = 'Please enter a valid service charge.';
      return;
    }

    const serviceData = {
      customer_id: Number(this.form.customer_id),
      bike_id: Number(this.form.bike_id),
      vehicle_number: this.form.vehicle_number.trim(),
      service_date: this.form.service_date,
      service_type: this.form.service_type,
      service_charge: Number(this.form.service_charge),
      service_status: this.form.service_status,
      problem_description: this.form.problem_description.trim()
    };

    this.saving = true;

    this.http.post(`${this.apiUrl}/services`, serviceData)
      .subscribe({

        next: (response) => {

          console.log('Service saved:', response);

          this.successMessage = 'Service saved successfully!';

          this.errorMessage = '';

          this.clearForm();

          this.loadServices();

          this.saving = false;

        },

        error: (error) => {

          console.error('Save service error:', error);

          this.errorMessage =
            error.error?.message ||
            error.error?.error ||
            'Unable to save service. Please check Flask backend.';

          this.saving = false;

        }

      });

  }

  // =====================================
  // UPDATE SERVICE STATUS
  // =====================================

  updateStatus(
    service: ServiceRecord,
    newStatus: string
  ): void {

    const oldStatus = service.service_status;

    if (oldStatus === newStatus) {
      return;
    }

    this.successMessage = '';
    this.errorMessage = '';

    service.service_status = newStatus;

    const statusData = {
      service_status: newStatus
    };

    this.http.put(
      `${this.apiUrl}/services/${service.service_id}/status`,
      statusData
    ).subscribe({

      next: (response) => {

        console.log('Service status updated:', response);

        this.successMessage = 'Service status updated successfully!';

        this.calculateDashboard();

      },

      error: (error) => {

        console.error('Status update error:', error);

        service.service_status = oldStatus;

        this.errorMessage =
          error.error?.message ||
          error.error?.error ||
          'Unable to update service status.';

        this.calculateDashboard();

      }

    });

  }

  // =====================================
  // CLEAR SERVICE FORM
  // =====================================

  clearForm(): void {

    this.form = {
      customer_id: null,
      bike_id: null,
      vehicle_number: '',
      service_date: this.getTodayDate(),
      service_type: '',
      service_charge: 0,
      service_status: 'Pending',
      problem_description: ''
    };

  }

  // =====================================
  // REFRESH SERVICE RECORDS
  // =====================================

  refreshServices(): void {

    this.successMessage = '';
    this.errorMessage = '';

    this.loadServices();

  }

}
