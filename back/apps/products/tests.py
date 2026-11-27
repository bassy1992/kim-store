import io
from unittest.mock import patch

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth.models import User
from config.storage import WebPImageStorage
from .models import Category, Product, ProductImage


class WebPImageStorageTests(SimpleTestCase):
    def _save_upload(self, filename, image_format, mode, color):
        image_buffer = io.BytesIO()
        Image.new(mode, (8, 8), color=color).save(image_buffer, format=image_format)
        uploaded_file = SimpleUploadedFile(
            filename,
            image_buffer.getvalue(),
            content_type=f'image/{image_format.lower()}',
        )
        expected_name = f'products/{filename.rsplit(".", 1)[0]}.webp'

        with (
            patch.object(
                WebPImageStorage,
                'get_available_name',
                return_value=expected_name,
            ),
            patch.object(
                WebPImageStorage,
                '_save',
                return_value=expected_name,
            ) as save,
        ):
            saved_name = WebPImageStorage().save(
                f'products/{filename}', uploaded_file
            )
            saved_content = save.call_args.args[1]
            saved_content.seek(0)
            saved_bytes = saved_content.read()

        return saved_name, saved_bytes

    def test_jpeg_and_png_uploads_are_saved_as_webp(self):
        test_images = (
            ('product.jpg', 'JPEG', 'RGB', (40, 80, 120)),
            ('product.jpeg', 'JPEG', 'RGB', (40, 80, 120)),
            ('product.png', 'PNG', 'RGBA', (255, 0, 0, 0)),
        )
        for filename, image_format, mode, color in test_images:
            with self.subTest(filename=filename):
                saved_name, saved_bytes = self._save_upload(
                    filename, image_format, mode, color
                )

                self.assertEqual(
                    saved_name, f'products/{filename.rsplit(".", 1)[0]}.webp'
                )
                with Image.open(io.BytesIO(saved_bytes)) as saved_image:
                    self.assertEqual(saved_image.format, 'WEBP')
                    if image_format == 'PNG':
                        self.assertEqual(saved_image.getpixel((0, 0))[3], 0)

    def test_other_file_types_are_passed_through_unchanged(self):
        for filename, content_type in (
            ('product.webp', 'image/webp'),
            ('document.pdf', 'application/pdf'),
        ):
            with self.subTest(filename=filename):
                original_bytes = b'unchanged upload'
                uploaded_file = SimpleUploadedFile(
                    filename, original_bytes, content_type=content_type
                )
                expected_name = f'products/{filename}'

                with (
                    patch.object(
                        WebPImageStorage,
                        'get_available_name',
                        return_value=expected_name,
                    ),
                    patch.object(
                        WebPImageStorage,
                        '_save',
                        return_value=expected_name,
                    ) as save,
                ):
                    saved_name = WebPImageStorage().save(
                        f'products/{filename}', uploaded_file
                    )
                    saved_content = save.call_args.args[1]
                    saved_content.seek(0)

                self.assertEqual(saved_name, f'products/{filename}')
                self.assertEqual(saved_content.read(), original_bytes)


class ProductModelTest(TestCase):
    """Test Product model"""
    
    def setUp(self):
        self.category = Category.objects.create(name='Test Category')
    
    def test_product_creation(self):
        """Test creating a product"""
        product = Product.objects.create(
            name='Test Product',
            description='Test description',
            price=99.99,
            category=self.category,
            stock_quantity=10
        )
        self.assertEqual(product.name, 'Test Product')
        self.assertEqual(product.slug, 'test-product')
        self.assertEqual(product.price, 99.99)
    
    def test_product_slug_generation(self):
        """Test automatic slug generation"""
        product = Product.objects.create(
            name='My Awesome Product',
            description='Test',
            price=50.00,
            category=self.category
        )
        self.assertEqual(product.slug, 'my-awesome-product')


class ProductAPITest(APITestCase):
    """Test Product API endpoints"""
    
    def setUp(self):
        self.category = Category.objects.create(name='Floral')
        self.product1 = Product.objects.create(
            name='Rose Perfume',
            description='Beautiful rose scent',
            price=89.00,
            category=self.category,
            stock_quantity=50,
            is_featured=True
        )
        self.product2 = Product.objects.create(
            name='Jasmine Perfume',
            description='Elegant jasmine scent',
            price=95.00,
            category=self.category,
            stock_quantity=30
        )
        self.admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@test.com',
            password='admin123'
        )
    
    def test_list_products(self):
        """Test listing products"""
        response = self.client.get('/api/products/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)
    
    def test_retrieve_product(self):
        """Test retrieving a single product"""
        response = self.client.get(f'/api/products/{self.product1.slug}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Rose Perfume')
    
    def test_filter_by_category(self):
        """Test filtering products by category"""
        response = self.client.get(f'/api/products/?category={self.category.slug}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)
    
    def test_filter_by_price_range(self):
        """Test filtering products by price range"""
        response = self.client.get('/api/products/?min_price=90&max_price=100')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_filter_featured(self):
        """Test filtering featured products"""
        response = self.client.get('/api/products/?featured=true')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_search_products(self):
        """Test searching products"""
        response = self.client.get('/api/products/?search=rose')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_pagination(self):
        """Test product pagination"""
        # Create more products
        for i in range(25):
            Product.objects.create(
                name=f'Product {i}',
                description='Test',
                price=50.00,
                category=self.category,
                stock_quantity=10
            )
        response = self.client.get('/api/products/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 20)  # Default page size
        self.assertIsNotNone(response.data['next'])
    
    def test_create_product_requires_admin(self):
        """Test that creating a product requires admin permissions"""
        data = {
            'name': 'New Product',
            'description': 'Test',
            'price': 100.00,
            'category': self.category.id,
            'stock_quantity': 10
        }
        response = self.client.post('/api/products/', data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_create_product_as_admin(self):
        """Test creating a product as admin"""
        self.client.force_authenticate(user=self.admin_user)
        data = {
            'name': 'New Product',
            'description': 'Test description',
            'price': 100.00,
            'category': self.category.id,
            'stock_quantity': 10
        }
        response = self.client.post('/api/products/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
